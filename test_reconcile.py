import unittest

from reconcile import find_unsettled, merchant_fee_cents


def lines(*pairs):
    return [{"payment_id": payment_id, "amount_cents": amount} for payment_id, amount in pairs]


class FindUnsettledTest(unittest.TestCase):
    def test_same_id_and_amount_is_settled(self):
        self.assertEqual(find_unsettled(lines(("p1", 1000)), lines(("p1", 1000))), [])

    def test_missing_id_is_unsettled(self):
        self.assertEqual(find_unsettled(lines(("p1", 1000)), []), ["p1"])

    def test_different_amount_is_unsettled(self):
        self.assertEqual(find_unsettled(lines(("p1", 2500)), lines(("p1", 2400))), ["p1"])

    def test_same_amount_under_another_id_is_unsettled(self):
        self.assertEqual(find_unsettled(lines(("p1", 1000)), lines(("p2", 1000))), ["p1"])

    def test_any_matching_line_settles(self):
        payments = lines(("p1", 2500))
        for amounts in [(2400, 2500), (2500, 2400)]:
            with self.subTest(amounts=amounts):
                settlements = lines(*(("p1", amount) for amount in amounts))
                self.assertEqual(find_unsettled(payments, settlements), [])

    def test_several_lines_without_match_is_unsettled(self):
        settlements = lines(("p1", 2400), ("p1", 2600))
        self.assertEqual(find_unsettled(lines(("p1", 2500)), settlements), ["p1"])

    def test_repeated_payment_is_settled_by_one_line(self):
        payments = lines(("p1", 2500), ("p1", 2500))
        self.assertEqual(find_unsettled(payments, lines(("p1", 2500))), [])

    def test_keeps_payment_order(self):
        payments = lines(("p3", 300), ("p1", 100), ("p2", 200))
        settlements = lines(("p2", 200), ("p1", 999))
        self.assertEqual(find_unsettled(payments, settlements), ["p3", "p1"])

    def test_no_payments(self):
        self.assertEqual(find_unsettled([], lines(("p1", 1000))), [])


class MerchantFeeCentsTest(unittest.TestCase):
    def assert_fees(self, *cases):
        for amount, rate, expected in cases:
            with self.subTest(amount=amount, rate=rate):
                self.assertEqual(merchant_fee_cents(amount, rate), expected)

    def test_half_cent_goes_up(self):
        self.assert_fees((250, "1", 3), (50, "1", 1), (1025, "2", 21), (4500, "0.5", 23))

    def test_half_cent_with_decimal_rate_is_exact(self):
        self.assert_fees((3000, "1.15", 35), (5500, "0.7", 39))

    def test_below_half_goes_down(self):
        self.assert_fees((149, "1", 1), (1005, "2.9", 29))

    def test_above_half_goes_up(self):
        self.assert_fees((151, "1", 2), (12345, "3.49", 431))

    def test_whole_and_zero_fees(self):
        self.assert_fees((1000, "2", 20), (0, "2.9", 0), (1000, "0", 0))

    def test_returns_int(self):
        self.assertIs(type(merchant_fee_cents(250, "1")), int)


if __name__ == "__main__":
    unittest.main()

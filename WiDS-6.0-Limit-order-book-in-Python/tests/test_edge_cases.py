
import unittest

from lob.events import Ack, Reject, Trade, VectorSink
from lob.types import Order, OrderType, Side
from lob.book import Book

ts = [0]


def mk(i, side, price, qty, typ=OrderType.LIMIT):
    ts[0] += 1
    return Order(i, side, price, qty, ts[0], typ, "X")


def run(book, order):
    sink = VectorSink()
    book.submit(order, sink)
    return sink.events


class EdgeCaseTests(unittest.TestCase):

    def test_failed_fok_does_not_change_book(self):
        book = Book()

        run(book, mk(1, Side.SELL, 100, 3))
        run(book, mk(2, Side.SELL, 101, 4))

        before = book.depth(5)

        events = run(
            book,
            mk(3, Side.BUY, 101, 10, OrderType.FOK)
        )

        self.assertEqual(
            events,
            [Reject(3, "FOK not fillable")]
        )

        after = book.depth(5)

        self.assertEqual(before, after)
        self.assertEqual(book.order_count(), 2)

    def test_invalid_modify_preserves_original_order(self):
        book = Book()

        run(book, mk(1, Side.BUY, 100, 5))
        run(book, mk(2, Side.BUY, 100, 5))

        sink = VectorSink()
        book.modify(1, 100, 0, sink)

        self.assertEqual(
            sink.events,
            [Reject(1, "invalid quantity")]
        )

        self.assertEqual(book.top().bid_qty, 10)

        events = run(
            book,
            mk(3, Side.SELL, 100, 5)
        )

        self.assertEqual(events[1].resting_id, 1)
        self.assertEqual(book.top().bid_qty, 5)


if __name__ == "__main__":
    unittest.main()

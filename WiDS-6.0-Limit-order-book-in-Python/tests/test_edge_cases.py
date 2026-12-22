
import unittest

from lob.events import Ack, Reject, Trade, VectorSink,Filled, Partial, CancelAck,ModifyAck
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

    def test_ioc_with_no_eligible_liquidity(self):
        book = Book()

        # Ask is at 100, but incoming buy IOC has a limit of 99.
        run(book, mk(1, Side.SELL, 100, 5))

        before = book.depth(5)

        events = run(
            book,
            mk(2, Side.BUY, 99, 3, OrderType.IOC)
        )

        self.assertEqual(
            events,
            [Ack(2), CancelAck(2)]
        )

        self.assertEqual(book.depth(5), before)
        self.assertEqual(book.order_count(), 1)


    def test_fok_fills_across_multiple_fifo_queues(self):
        book = Book()

        # Two orders at 101, followed by one order at 102.
        run(book, mk(1, Side.SELL, 101, 2))
        run(book, mk(2, Side.SELL, 101, 3))
        run(book, mk(3, Side.SELL, 102, 4))

        incoming = mk(4, Side.BUY, 102, 9, OrderType.FOK)

        events = run(book, incoming)

        self.assertEqual(
            events,
            [
                Ack(4),
                Trade(4, 1, 101, 2, incoming.ts),
                Filled(1),
                Trade(4, 2, 101, 3, incoming.ts),
                Filled(2),
                Trade(4, 3, 102, 4, incoming.ts),
                Filled(3),
                Filled(4)
            ]
        )

        self.assertEqual(book.order_count(), 0)
        self.assertEqual(book.depth(5).asks, [])


    def test_crossing_modify_is_passive(self):
        book = Book()

        run(book, mk(1, Side.BUY, 99, 5))
        run(book, mk(2, Side.SELL, 101, 4))

        sink = VectorSink()

        book.modify(1, 102, 5, sink)

        self.assertEqual(
            sink.events,
            [ModifyAck(1, 102, 5)]
        )

        top = book.top()

        self.assertEqual(top.best_bid, 102)
        self.assertEqual(top.best_ask, 101)

        # Both orders remain in the book. No trade occurred.
        self.assertEqual(book.order_count(), 2)
        self.assertEqual(book.depth(5).bids[0].qty, 5)
        self.assertEqual(book.depth(5).asks[0].qty, 4)
if __name__ == "__main__":
    unittest.main()

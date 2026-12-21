"""YOUR JOB: implement the Book.

One Book = one symbol. It keeps resting orders on two sides (bids, asks), matches
incoming orders by price-time priority, and reports everything that happens by
calling sink.on_event(<event>) with the dataclasses from lob/events.py.

The tiers below match the grader (python grade.py --tier N). Do them in order.
Read docs/DESIGN.md first: the data-structure discussion there is the
best hint you will get. The authoritative educational rules are in docs/SPECIFICATION.md.
"""
from __future__ import annotations

from .events import (Ack, CancelAck, Filled, ModifyAck, Partial, Reject,  # noqa: F401
                     STPCancel, Trade)
from .types import (DepthLevel, MarketDepth, Order, OrderType, RestingOrder,  # noqa: F401
                    Side, STPMode, TopOfBook)
from bisect import insort
from collections import OrderedDict

class Book:
    def __init__(self, stp: STPMode = STPMode.NONE) -> None:
        self.stp = stp
        # TODO (Tier 1): choose your data structures.
        #   - How do you keep each side sorted by price (best first)?
        #   - How do you keep FIFO order inside one price level?
        #   - How do you cancel an order by id without scanning the whole book?
        # Think about the complexity of every operation before you start typing.
        self._bid_prices=[]
        self._ask_prices=[]
        self._asks={}
        self._bids={}
        self._order_index={}
        self._order_count=0
    def _add_order(self,order: RestingOrder) -> None:
        if order.side == Side.BUY:
            prices=self._bid_prices
            levels=self._bids
        else:
            prices=self._ask_prices
            levels=self._asks
        price=order.price

        if price not in levels:
            levels[price]={
                "orders":OrderedDict(),
                "total_qty":0
            }
            if order.side==Side.BUY:
                insort(prices,-price)
            else:
                insort(prices,price)
        levels[price]["orders"][order.id]=order
        levels[price]["total_qty"]+=order.remaining
        self._order_index[order.id]=(order.side,price)
        self._order_count+=1

    def _remove_order(self,order_id:int) -> RestingOrder:
        side,price=self._order_index[order_id]
        if side==Side.BUY:
            levels=self._bids
            prices=self._bid_prices
            stored_price=-price
        else:
            levels=self._asks
            prices=self._ask_prices
            stored_price=price
        level=levels[price]
        order=level["orders"].pop(order_id)
        level["total_qty"]-=order.remaining
        del self._order_index[order_id]
        self._order_count-=1
        if not level["orders"]:
            del levels[price]
            prices.remove(stored_price)
        return order
    # ------------------------------------------------------------------ Tier 1
    def submit(self, order: Order, sink) -> None:
        """Process a new order. Limit and Market for Tier 1; IOC/FOK in Tier 2.

        Order of checks and events (the grader is strict about this):
          1. Reject("invalid price")      if type != MARKET and price <= 0
          2. Reject("invalid quantity")   if qty <= 0
          3. Reject("duplicate order id") if id is already resting in this book
          4. (Tier 2) FOK: Reject("FOK not fillable") if the full qty can't fill now
          5. Ack(order.id)
          6. match against the opposite side; for every fill emit
             Trade(aggressor, resting, resting_price, qty, order.ts) then
             Filled(resting_id) if the resting order is now fully done
          7. if fully filled: Filled(order.id)
             else LIMIT: rest the remainder, and if it traded at all emit Partial(id, remaining)
                  MARKET/IOC: if it traded at all emit Partial(id, remaining), then CancelAck(id)
        """
        if order.type!=OrderType.MARKET and order.price<=0:
            sink.on_event(Reject(order.id,"invalid price"))
            return
        if order.qty<=0:
            sink.on_event(Reject(order.id,"invalid quantity"))
            return
        if order.id in self._order_index:
            sink.on_event(Reject(order.id,"duplicate order id"))
            return
        if order.side == Side.BUY:
            opposite_prices=self._ask_prices
            opposite_levels=self._asks
        else:
            opposite_levels=self._bids
            opposite_prices=self._bid_prices
        if order.type==OrderType.FOK:
            available_qty=0
            for stored_prices in opposite_prices:
                if order.side==Side.BUY:
                    price=stored_prices
                else:
                    price=-stored_prices
                if order.side==Side.BUY and price>order.price:
                    break
                if order.side==Side.SELL and price<order.price:
                    break
                available_qty+=opposite_levels[price]["total_qty"]
                if available_qty>=order.qty:
                    break
            if available_qty<order.qty:
                sink.on_event(Reject(order.id,"FOK not fillable"))
                return
        sink.on_event(Ack(order.id))
        remaining_qty=order.qty
        traded_qty=0
        if order.side==Side.BUY:
            opposite_prices=self._ask_prices
            opposite_levels=self._asks
        else:
            opposite_levels=self._bids
            opposite_prices=self._bid_prices
        while remaining_qty>0 and opposite_prices:
            stored_prices=opposite_prices[0]
            if order.side==Side.BUY:
                best_price=stored_prices
            else:
                best_price=-stored_prices
            if order.type!=OrderType.MARKET:
                if order.side==Side.BUY and best_price > order.price:
                    break
                if order.side==Side.SELL and best_price < order.price:
                    break
            level=opposite_levels[best_price]
            resting_id=next(iter(level["orders"]))
            resting_order=level["orders"][resting_id]
            fill_qty=min(remaining_qty,resting_order.remaining)
            resting_order.remaining-=fill_qty
            level["total_qty"] -= fill_qty
            remaining_qty-=fill_qty
            traded_qty+=fill_qty
            sink.on_event(
                Trade(
                    order.id,
                    resting_id,
                    best_price,
                    fill_qty,
                    order.ts
                )
            )
            if resting_order.remaining ==0:
                self._remove_order(resting_order.id)
                sink.on_event(Filled(resting_order.id))
        if remaining_qty ==0:
            sink.on_event(Filled(order.id))
            return
        if traded_qty > 0:
            sink.on_event(Partial(order.id,remaining_qty))
        if order.type == OrderType.LIMIT:
            resting_order= RestingOrder(
                id=order.id,
                trader_id=order.trader_id,
                side=order.side,
                price=order.price,
                remaining=remaining_qty,
                ts=order.ts
            )
            self._add_order(resting_order)
        else:
            sink.on_event(CancelAck(order.id))   
        # raise NotImplementedError("Tier 1: submit")

    def cancel(self, order_id: int, sink) -> None:
        """Remove a resting order. CancelAck(id), or Reject(id, "order not found")."""
        if order_id not in self._order_index:
            sink.on_event(Reject(order_id,"order not found"))
            return
        self._remove_order(order_id)
        sink.on_event(CancelAck(order_id))
        # raise NotImplementedError("Tier 1: cancel")

    def top(self) -> TopOfBook:
        """Best bid/ask prices and the TOTAL resting qty at each best price."""
        best_bid=-self._bid_prices[0] if self._bid_prices else None
        best_ask=self._ask_prices[0] if self._ask_prices else None
        bid_qty=self._bids[best_bid]["total_qty"] if best_bid is not None else 0
        ask_qty=self._asks[best_ask]["total_qty"] if best_ask is not None else 0
        return TopOfBook(
            best_bid=best_bid,
            best_ask=best_ask,
            bid_qty=bid_qty,
            ask_qty=ask_qty
        )
        # raise NotImplementedError("Tier 1: top")

    def depth(self, levels: int) -> MarketDepth:
        """Up to `levels` price levels per side, best first. Each level aggregates
        total qty and the number of orders at that price."""
        if levels<=0:
            return MarketDepth(bids=[],asks=[])
        bids=[]
        asks=[]
        for stored_prices in self._bid_prices[:levels]:
            price=-stored_prices
            level=self._bids[price]

            bids.append(
                DepthLevel(
                    price=price,
                    qty=level["total_qty"],
                    order_count=len(level["orders"]),
                )
            )
        for stored_prices in self._ask_prices[:levels]:
            price=stored_prices
            level=self._asks[price]
        
            asks.append(
                DepthLevel(
                    price=price,
                    qty=level["total_qty"],
                    order_count=len(level["orders"]),
                )
            )
        return MarketDepth(bids=bids,asks=asks)     
        # raise NotImplementedError("Tier 1: depth")

    def order_count(self) -> int:
        """Number of orders currently resting in this book."""
        return self._order_count
        # raise NotImplementedError("Tier 1: order_count")

    # ------------------------------------------------------------------ Tier 2
    def modify(self, order_id: int, new_price: int, new_qty: int, sink) -> None:
        """Reprice and/or resize a RESTING order. Passive: never matches, even if
        the new price crosses. The order goes to the BACK of its (new) queue.
        Check order: not found -> Reject("order not found"); new_qty <= 0 ->
        Reject("invalid quantity"); new_price <= 0 -> Reject("invalid price").
        On success emit ModifyAck(id, new_price, new_qty). No other events."""
        # raise NotImplementedError("Tier 2: modify")
        if order_id not in self._order_index:
            sink.on_event(Reject(order_id,"order not found"))
            return
        if new_qty <= 0:
            sink.on_event(Reject(order_id,"invalid quantity"))
            return
        if new_price <= 0:
            sink.on_event(Reject(order_id,"invalid price"))
            return
        side , old_price = self._order_index[order_id]
        if side == Side.BUY:
            order = self._bids[old_price]["orders"][order_id]
        else:
            order = self._asks[old_price]["orders"][order_id]
        self._remove_order(order_id)
        order.price = new_price
        order.remaining = new_qty
        self._add_order(order)
        sink.on_event(ModifyAck(order_id,new_price,new_qty))
        

    # ------------------------------------------------------------------ Optional Cancel Newest
    # When a nonzero incoming trader ID equals an eligible resting trader ID,
    # emit STPCancel then CancelAck for the aggressor and stop. Earlier trades
    # stay done; resting order untouched; no Partial on STP cancellation.
    # FOK precheck must stop at the first eligible self-order, not skip it.
    # Reject before ACK if insufficient liquidity before that point.

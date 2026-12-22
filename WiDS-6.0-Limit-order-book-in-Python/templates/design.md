# Design Notes

**Name:** Dev Sharma  
**Project:** Limit Order Book in Python  
**Week:** 1 and 2

---
### This file is created entirely with the use of Ai 
## 1. Data Structures

### Price levels (how each side is stored and sorted)

I use two separate dictionaries, `_bids` and `_asks`, to store price levels. Each price level contains an `OrderedDict` of resting orders and a `total_qty` field that tracks the aggregate remaining quantity.

I maintain separate sorted price lists, `_bid_prices` and `_ask_prices`. Bid prices are stored as negative values so that the highest bid appears first, while ask prices are stored in ascending order so that the lowest ask appears first.

### FIFO inside a level

I use Python's `OrderedDict` to store orders at each price level. Since it preserves insertion order, the oldest order is always at the beginning of the dictionary. I retrieve it using `next(iter(level["orders"]))`, ensuring price-time priority.

### Finding an order by ID

I maintain a global `_order_index` dictionary that maps each resting order ID to its `(side, price)`. This allows me to locate the relevant price level directly without searching through every order. Once the level is found, I remove the order from its `OrderedDict`.

---

## 2. Complexity Analysis

Let:
- `n` = number of orders at a price level.
- `m` = number of price levels.
- `k` = number of price levels requested by `depth()`.

| Operation | Cost | Explanation |
|---|---|---|
| Submit | Depends on matched orders and price levels visited | Finding the best opposing price is O(1). Matching each resting order involves O(1) average dictionary operations. Creating or removing price levels can cost O(m) due to sorted Python lists. |
| Cancel | O(1) average if the price level remains; O(m) if it becomes empty | The order index locates the order directly. Removing the last order at a level also requires removing that price from the sorted list. |
| Top | O(1) | The best bid and ask are at index 0 of their respective sorted price lists. |
| Depth(k) | O(k) | Reads the first k price levels from each side and returns their aggregate quantities and order counts. |
| Modify | O(m) worst case | Removes and reinserts the order. Sorted price-list insertion or deletion may require shifting elements. |

A submission may match multiple resting orders and visit multiple price levels, so its total cost depends on the amount of liquidity consumed.

---

## 3. What I Would Change and Why

For Week 1, I chose sorted Python lists because they are simple to implement and make retrieving the best bid and ask efficient. However, inserting and removing price levels requires shifting list elements, which becomes expensive when the number of price levels grows.

For a larger, performance-critical order book, I would consider using a balanced tree or another ordered data structure to support more efficient price-level insertion and deletion. I would also benchmark alternative structures before choosing one.

---

## 4. Week 2 — Advanced Engine Design

### 4.1 Shared logic between Market, IOC and FOK orders

Market, IOC and FOK orders use the same matching loop to execute trades against the opposite side of the book. All three follow price-time priority and execute at the resting order's price.

Their differences are:

- **Market:** Ignores the limit price and executes against available liquidity. Any unfilled quantity is cancelled.
- **IOC:** Respects its limit price, executes immediately and cancels any unfilled quantity. It never rests.
- **FOK:** Respects its limit price and first performs a read-only feasibility scan. It enters the matching loop only if the entire requested quantity can be filled.

This allows the engine to reuse its matching logic instead of implementing separate matching algorithms for each order type.

### 4.2 FOK feasibility scan and its complexity

Before executing a FOK order, the engine scans the opposite side of the book to calculate the total eligible quantity.

It visits eligible price levels and adds their aggregate quantities until either the requested quantity is available or no more eligible levels remain.

Each price-level lookup and aggregate quantity read takes average O(1) time.

If the scan visits `L` eligible price levels, its time complexity is O(L). In the worst case, it visits all `m` price levels, giving O(m) time complexity.

The scan does not modify orders, quantities, queues or indexes. If sufficient liquidity is unavailable, the engine emits a REJECT event without an ACK, trade or change to the book.

### 4.3 How modify maintains order-index consistency

The engine maintains an `_order_index` dictionary that maps each resting order ID to its side and price.

When an order is modified:

1. The existing order is located using `_order_index`.
2. The order is removed using `_remove_order()`.
3. Its price-level quantity, order index and order count are updated during removal.
4. Its price and remaining quantity are changed.
5. `_add_order()` reinserts it into the appropriate price level and updates the index, aggregate quantity and order count.
6. The order is placed at the back of its new FIFO queue.

This remove-and-reinsert approach keeps the order index, price-level quantities, order count and FIFO ordering consistent.

Modify is passive in this project. It does not execute trades, even if the modified order crosses the opposite side of the book.

### 4.4 Complexity of modify

Removing an order and reinserting it generally involves average O(1) dictionary operations when its price level already exists.

However, if a price level becomes empty or a new price level must be created, the sorted price list may require O(m) time for deletion or insertion because its elements need to be shifted.

Therefore, modify has O(m) worst-case time complexity with the current sorted-list implementation.

---

## 5. Week 2 — Edge-Case Testing

I added five custom edge-case tests in `tests/test_edge_cases.py` to verify the behaviour of the engine beyond the supplied test cases.

### Test 1: Failed FOK does not change the book

Two sell orders are placed at prices 100 and 101. A BUY FOK order requests more quantity than is available at or below its limit price.

The engine must reject the order without changing the book.

This verifies that the FOK feasibility scan is read-only and that aggregate quantities and order counts remain consistent.

### Test 2: Invalid modify preserves the original order

Two buy orders are placed at the same price. The first order is modified with an invalid quantity of zero.

The modification must be rejected, and the original FIFO position must remain unchanged.

A subsequent market sell verifies that the first order still executes before the second.

### Test 3: IOC with no eligible liquidity

A sell order is placed at price 100. A BUY IOC order arrives with a limit price of 99.

Since no ask is available at or below the limit, the incoming order receives ACK followed by CANCEL_ACK.

The original resting order remains unchanged, and the IOC order never rests.

### Test 4: FOK across multiple FIFO queues

Three sell orders are placed:
- 2 units at price 101.
- 3 units at price 101.
- 4 units at price 102.

A BUY FOK order requests all 9 units at a limit price of 102.

The engine must execute against the two orders at 101 in FIFO order, followed by the order at 102. All resting orders and the incoming order are filled.

This verifies FIFO priority, price priority and matching across multiple price levels.

### Test 5: Crossing modify remains passive

A buy order is initially placed at 99 and a sell order at 101. The buy order is modified to price 102.

The resulting best bid is 102 and best ask is 101. Both orders remain in the book, and no trade occurs.

This verifies that passive modification does not invoke the matching loop and that the book's indexes and aggregate quantities remain consistent.

---

## 6. Week 2 Testing Results

The implementation was tested using the supplied grader traces and unit tests.

| Test category | Result |
|---|---:|
| Tier 1 grader traces | 3/3 passed |
| Tier 2 grader traces | 4/4 passed |
| Supplied unit tests | 9/9 passed |
| Custom edge-case tests | 5/5 passed |
| Total unit tests | 14/14 passed |
| Total mandatory grader traces | 7/7 passed |

The tests cover basic matching, FIFO priority, partial fills, cancellations, IOC execution, FOK all-or-nothing execution, passive modification and important edge cases.

---

## 7. Research Question

**Does order-flow imbalance help predict short-term price movements beyond depth imbalance, and does its usefulness change under different market conditions, such as low liquidity, high volatility, and the presence of informed traders?**
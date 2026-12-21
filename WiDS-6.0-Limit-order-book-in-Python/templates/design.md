# Design notes

Name: Dev Sharma  
Week: 1

## Data structures

- **Price levels (how each side is stored and sorted):** I use two separate dictionaries, `_bids` and `_asks`, to store price levels. Each price level contains an `OrderedDict` of resting orders and a `total_qty` field that tracks the aggregate remaining quantity. I maintain separate sorted price lists, `_bid_prices` and `_ask_prices`. Bid prices are stored as negative values so that the highest bid appears first, while ask prices are stored in ascending order so that the lowest ask appears first.

- **FIFO inside a level:** I use Python's `OrderedDict` to store orders at each price level. Since it preserves insertion order, the oldest order is always at the beginning of the dictionary. I retrieve it using `next(iter(level["orders"]))`, ensuring price-time priority.

- **Finding an order by id:** I maintain a global `_order_index` dictionary that maps each resting order ID to its `(side, price)`. This allows me to locate the relevant price level directly without searching through every order. Once the level is found, I remove the order from its `OrderedDict`.

## Complexity (n = orders at a level, m = price levels)

| Operation | Cost | Why |
|---|---|---|
| submit | O(m + n) per insertion/match step in the worst case | Finding the best opposing price is O(1). Inserting or removing a price in a sorted Python list can take O(m), while accessing the FIFO order is O(1). A submission may match multiple resting orders. |
| cancel | O(n + m) | The order index finds the price level in O(1), and `OrderedDict` removes the order by ID in O(1) average time. Removing an empty price level from the sorted list costs O(m). |
| top | O(1) | The best bid and ask are at index 0 of their respective sorted price lists. Aggregate quantities are already maintained at each level. |
| depth(k) | O(k) | The method reads the first k price levels from each side and returns their aggregate quantities and order counts. |

## What I would change and why

For Week 1, I chose sorted Python lists because they are simple to implement and make retrieving the best bid and ask efficient. However, inserting and removing price levels requires shifting list elements, which becomes expensive when the number of price levels grows. For a larger, performance-critical order book, I would consider using a balanced tree or another ordered data structure to support more efficient price-level insertion and deletion. I would also benchmark alternative structures before choosing one.

Research Question:::::: Does order-flow imbalance help predict short-term price movements beyond depth imbalance, and does its usefulness change under different market conditions, such as low liquidity, high volatility, and the presence of informed traders?


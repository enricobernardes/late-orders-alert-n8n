# Which orders will be late? A daily alert built in n8n

Every morning the workflow reads the open orders, keeps the ones that will probably miss the promised date and writes a short list with the first step for each one.

![Workflow](images/workflow.png)

## Problem
The team finds out an order is late when the customer complains. **Which orders should someone call about today, while there is still time?**

## Data
Real, anonymized orders from a Brazilian marketplace ([Olist](https://github.com/olist/work-at-olist-data)), 2016 to 2018. The daily file is **simulated**: `open_orders.py` goes back to a past morning and exports only what was known then.

## The rule
Every route has a typical delivery time (the median of past deliveries). If the **typical days left** are more than the **days to the deadline**, the order goes on the list.

## Results
On March 5, 2018, 3,866 open orders became a list of **20** ([see the alert](output/late_orders_2018-03-05.md)).

Replaying the 226 days from January to mid-August 2018:

| | |
|---|---|
| Orders alerted | 1,337 (about 6 new per day) |
| Really late | **59%**, against 9.7% of all orders |
| Typical warning | 4 days before the deadline |
| Late orders caught in advance | **15%** |

## Conclusion
It is a short list worth calling about: 6 out of 10 are really late. It is **not** a safety net, because most late orders look normal until the deadline. Looser rules catch more, but the list grows and gets less reliable.

## Limitations
- The alert is saved as a file. Sending it by e-mail or Slack needs one more node and a login.
- If no order is at risk that day, no file is written.
- "Late" includes orders never marked as delivered.

## How to run
```
pip install pandas numpy
python open_orders.py 2018-03-05      # creates open_orders.csv
python open_orders.py backtest        # checks the rule on 2018
docker run -it --rm -p 5678:5678 -v "$PWD":/data -e N8N_RESTRICT_FILE_ACCESS_TO=/data docker.n8n.io/n8nio/n8n
```
Open http://localhost:5678, import `workflow.json` and click Execute.

## Tech stack
n8n · JavaScript (one node) · Python (pandas)

---
*Built with AI assistance (Claude) for code and writing; the business question, the decisions and the conclusions are mine.*

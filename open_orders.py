"""Builds the file the n8n workflow reads every morning, and checks if the rule works.

python open_orders.py 2018-03-05     -> open_orders.csv with the orders still on the way that morning
python open_orders.py backtest       -> replays every day of Jan-Aug 2018 and counts how often the alert was right
"""
import os
import sys
import numpy as np
import pandas as pd

URL = 'https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/olist_{}_dataset.csv'
MIN_HISTORY = 30          # a route needs 30 past deliveries; with fewer, use the customer's state


def load(table):
    path = f'data/{table}.csv'
    os.makedirs('data', exist_ok=True)
    if not os.path.exists(path):
        pd.read_csv(URL.format(table)).to_csv(path, index=False)
    return pd.read_csv(path)


def orders():
    items = load('order_items').sort_values(['order_id', 'order_item_id']).drop_duplicates('order_id')
    d = (load('orders').merge(items[['order_id', 'seller_id']])
         .merge(load('customers')[['customer_id', 'customer_state']])
         .merge(load('sellers')[['seller_id', 'seller_state']]))
    d = d[~d.order_status.isin(['canceled', 'unavailable'])].copy()
    for new, old in {'bought': 'order_purchase_timestamp', 'posted': 'order_delivered_carrier_date',
                     'delivered': 'order_delivered_customer_date', 'promised': 'order_estimated_delivery_date'}.items():
        d[new] = pd.to_datetime(d[old]).dt.normalize()
    d['route'] = d.seller_state + ' > ' + d.customer_state
    return d


def snapshot(d, today):
    """Orders still on the way on that day. Uses only deliveries finished BEFORE that day."""
    today = pd.Timestamp(today)
    past = d[(d.delivered < today) & d.posted.notna()]
    days = (past.delivered - past.posted).dt.days
    by_route = days.groupby(past.route).agg(['size', 'median'])
    by_state = days.groupby(past.customer_state).median()
    x = d[(d.bought <= today) & ((d.delivered > today) | d.delivered.isna()) & (d.promised > today)].copy()
    typical = (x.route.map(by_route[by_route['size'] >= MIN_HISTORY]['median'])
               .fillna(x.customer_state.map(by_state)).fillna(days.median()))
    on_road = x.posted <= today
    x['with_carrier'] = np.where(on_road, 'yes', 'no')
    # what is left = typical trip of the route minus the days already on the road (not posted yet: whole trip + 1 day)
    x['typical_days_left'] = np.where(on_road, np.maximum(1, typical - (today - x.posted).dt.days), typical + 1)
    x['days_to_deadline'] = (x.promised - today).dt.days
    return x


def backtest(d):
    alerts, everyone, days = [], [], pd.date_range('2018-01-02', '2018-08-15')
    for day in days:
        x = snapshot(d, day)
        x['late'] = (x.delivered > x.promised) | x.delivered.isna()
        everyone.append(x[['order_id', 'late']])
        alerts.append(x[x.typical_days_left > x.days_to_deadline][['order_id', 'late', 'days_to_deadline']])
    first, seen = pd.concat(alerts).drop_duplicates('order_id'), pd.concat(everyone).drop_duplicates('order_id')
    print(f'Days replayed: {len(days)} | orders seen: {len(seen):,} | late: {seen.late.sum():,} ({seen.late.mean():.1%})')
    print(f'Orders on the list per day: {len(pd.concat(alerts)) / len(days):.0f} | new per day: {len(first) / len(days):.0f}')
    print(f'Orders alerted: {len(first):,} | really late: {first.late.mean():.0%}')
    print(f'Late orders caught in advance: {first.late.sum() / seen.late.sum():.0%} | typical warning: {first.days_to_deadline.median():.0f} days')


if __name__ == '__main__':
    base, arg = orders(), sys.argv[1] if len(sys.argv) > 1 else '2018-03-05'
    if arg == 'backtest':
        backtest(base)
    else:
        out = snapshot(base, arg)
        out['report_date'], out['promised_date'] = arg, out.promised.dt.strftime('%Y-%m-%d')
        cols = ['report_date', 'order_id', 'route', 'with_carrier', 'promised_date', 'days_to_deadline', 'typical_days_left']
        out[cols].to_csv('open_orders.csv', index=False)
        print(f'{len(out):,} open orders on {arg}')

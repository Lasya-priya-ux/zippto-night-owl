# CFO Memo: Should Zippto scale midnight-4AM delivery?

**Decision: Keep night delivery live, but do NOT scale the free-delivery
promo as-is. Fix the night-store fixed-cost structure before expanding
further.**

## The decision in one line
Night delivery is not a money pit by design — it loses money mainly
because of a fixed cost (₹2,300/store/night) spread over too few
orders, not because of rider pay or demand quality. That is a fixable
operating problem, not a reason to kill the channel. But the
free-delivery lever we tested to grow it is not working and should be
turned off or redesigned.

## Evidence

**1. Night orders are margin-negative, but the loss is structural, not
operational.**
Night orders lose ~₹23-33/order on average (the exact figure depends on
the cost-allocation method used; see unit economics), driven mainly by
how thin volume is spread over the fixed ₹2,300/store/night cost.
Rider pay and packaging are a smaller factor. Crucially, operational
quality at night is *good*: on-time delivery is actually **higher** at
night (80.3%) than during the day (66.6%). This is a volume/cost-
allocation problem, not a broken channel.

**2. The loss has been stable since launch — this is not a ramp-up
problem that will fix itself with time.**
Night delivery launched at close to full volume (~4,000 orders/week)
from day one, and average margin per order has stayed in a tight,
stable band of roughly -₹28 to -₹35 every single week since launch,
with no improving or worsening trend. (An earlier internal pass
mistakenly read a ramp-up and improvement pattern into the data before
launch; that was traced to a data issue — see Risks — and does not
hold up once corrected.) The practical implication is the same either
way: this loss will not close on its own with more time, and needs a
deliberate structural fix (more night volume per store, fewer
night-enabled stores per city, or a cost/pricing change).

**3. The free-delivery experiment does not justify scaling as a growth
lever.**
It does **not** increase how many customers try night delivery
(conversion lift +1.7%, not statistically significant). It does
increase order frequency among existing night users (+14.9%, p<0.00001)
— but that lift has decayed from +36.6% in week 1 to effectively 0% by
week 8, and it comes at a direct margin cost (waived delivery fee).
Scaling a promo whose effect has already decayed to zero is not a
defensible growth bet.

## Bonus finding: night delivery may be substituting, not adding, demand
Night users place statistically significantly *fewer* daytime orders on
average than non-night users (3.44 vs 3.97/user since launch,
p<0.00001), and 13.7% of night users order exclusively at night. This
suggests a meaningful share of night volume is cannibalized daytime
demand, not pure incremental growth — the true upside of the channel is
likely smaller than the raw night-order count implies. (See
`report/bonus_night_day_habit.md`.)

## Risks / what could be wrong here
- **A data quality issue we found and fixed mid-analysis materially
  changed our numbers, and could still be hiding smaller effects.**
  Every refund row was timestamped at refund-*processing* time (exactly
  +6h after the original order), not order-placement time. Using the
  refund's own timestamp to bucket it into night/day misclassified 43%
  of refunds - this made an early period look like a volatile, loss-
  heavy "ramp-up" in night delivery that never actually happened (it
  was daytime refunds being misfiled as night events before night
  delivery had even launched). After reattributing refunds to their
  original order's time, overall night margin moved from -₹94/order to
  -₹33/order, and the refund-rate gap (night vs day) shrank from ~2x to
  ~1.5x. We re-ran the full pipeline after catching this, but it is a
  reminder that other subtle timestamp/attribution issues could still
  be lurking in ways we haven't tested for.
- **Tenure imbalance** between experiment groups was statistically
  significant (p=0.009) though practically tiny (3 days out of ~255) —
  with 42,000 users, trivial differences can look "significant"; this
  is unlikely to explain the frequency effect but is worth flagging.
- The **novelty-decay read assumes week-to-week comparisons are
  apples-to-apples** — city mix or store rollout timing shifting
  within the window could also produce a declining trend; we did not
  fully isolate this.
- Margin figures depend on an allocation choice for the fixed
  night-store cost (spread over actual orders vs. all store-nights
  including zero-order ones); the two methods give different
  magnitudes (though the same direction/conclusion).
- 16 weeks is a short observation window for a habit-formation claim —
  the 85.7% night-repeat-rate is encouraging but based on a small base
  (~9,000 customers).

## Recommendation
1. Keep night delivery running — the underlying channel economics are
   fixable, and repeat/on-time metrics show real demand and good ops.
2. Pause or redesign the free-delivery promo — its growth effect has
   already decayed to zero and it's actively costing margin.
3. Attack the fixed-cost side: fewer, better-utilized night-enabled
   stores per city rather than 4 per city uniformly, prioritizing
   Bengaluru/Mumbai (least negative) over Hyderabad/Gurugram (most
   negative).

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
Night orders lose ~₹23-94/order (varies by period/method; see unit
economics) depending mainly on how thin volume is spread over the fixed
₹2,300/store/night cost. Rider pay and packaging are a smaller factor.
Crucially, operational quality at night is *good*: on-time delivery is
actually **higher** at night (80.3%) than during the day (66.6%). This
is a volume/cost-allocation problem, not a broken channel.

**2. Losses shrank sharply with scale but then plateaued — they are not
on track to reach breakeven on their own.**
When night volume jumped ~20x around week 9 of the pilot (likely a
marketing push), average loss per order fell from ~₹1,300 to ~₹35-40
and has stayed flat there for 8 straight weeks. Time alone will not
close this gap; it needs either more night volume per store, fewer
night-enabled stores per city, or a cost/pricing change.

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

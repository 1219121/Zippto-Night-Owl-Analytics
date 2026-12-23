# Zippto Night Owl: CFO Decision Memo (DRAFT)
Analysis period: 28 September to 22 November 2026 (IST)

## Executive recommendation
**Do not roll out blanket free delivery further without improving the variable contribution economics and validating the financial model.** Consider a carefully targeted test with contribution margin per assigned user as the primary financial guardrail.

## Evidence from completed initial analysis
- 29,343 night orders within 173,726 launch-period delivered orders (16.89%).
- Day AOV ₹575.30; night AOV ₹475.08.
- Overall initially modeled night contribution: **-₹24.36/order**, totaling **-₹714,893.05**, subject to cost-model audit (includes fixed costs unlike A/B variable margin).
- Free-delivery A/B: 21,098 users and 15,754 night orders, versus control 20,902 and 13,589.
- Orders per assigned user: 0.7467 vs 0.6501, +14.85% lift. Welch p=1.66e-10; 95% CI in absolute orders/user [+0.0670,+0.1262].
- Conversion: 21.53% vs 21.18%; the difference was not statistically significant (p=0.3773).
- AOV: ₹475.54 vs ₹474.54, about ₹0.99 higher under treatment; statistical significance NOT YET tested.
- Initial variable contribution: **₹25.71 vs ₹38.44 per assigned user**. Difference **-₹12.73**, 95% CI [-₹14.35,-₹11.12], p=7.31e-54, subject to formula review.
- Weekly observed frequency lift went from +36.57% in Week 1 to about -0.03% in Week 8. Consistent with possible novelty; not proof of its cause.

## Action plan
1. Audit refund and discount signs, rider/packaging costs and fixed store-night cost application. Reconcile dashboards with Q6/Q12 outputs.
2. Evaluate targeted, capped incentives by city and customer segment and monitor margin/user, frequency and retention.
3. Avoid extrapolating eight weeks of behavior beyond measured period; measure longer term outcomes before any rollout.
4. Validate customer pre-period covariates, missing data, and AOV uncertainty.

## Caveats
- Randomization sample-ratio p=0.3389 assesses numerical split only, not pre-treatment covariate balance.
- All 42,000 assignments have date-only `2026-09-28`. Interpreted as launch midnight IST; no UTC conversion. This matches the business launch specification but needs documentation in the final submission.
- Variable margin per order/user in the experiment excludes fixed night-store overhead. Do not compare it directly with overall night contribution after fixed costs.
- Confirm the repeat-rate **definition** before quoting the previously computed 85.72% night figure.

## Final sign-off checklist
[ ] Source/cost formula reconciled  [ ] Data file permissible to publish  [ ] Final table/figure screenshots inserted  [ ] Dashboard URL added

# Every retrieval score, one sorted list (computed before any model run)

Suggested by Kamal Mosadegh: if the groups interleave, that is the result. They do.

```
0.94  true repeat                              case-0021  env-tax-rate-missing
0.94  true repeat                              case-0022  env-tax-rate-missing
0.94  true repeat                              case-0023  env-database-down
0.94  true repeat                              case-0024  env-database-down
0.93  true repeat                              case-0007  pb-checkout-validation
0.93  true repeat                              case-0008  pb-checkout-validation
0.93  true repeat                              case-0009  tb-checkout-locator
0.93  true repeat                              case-0010  tb-checkout-locator
0.93  true repeat                              case-0015  tb-password-typo
0.93  true repeat                              case-0016  tb-password-typo
0.92  true repeat                              case-0001  pb-sort-price
0.92  true repeat                              case-0002  pb-sort-price
0.92  true repeat                              case-0003  pb-tax-rounding
0.92  true repeat                              case-0004  pb-tax-rounding
0.92  true repeat                              case-0005  pb-cart-remove
0.92  true repeat                              case-0006  pb-cart-remove
0.92  true repeat                              case-0011  tb-confirmation-text
0.92  true repeat                              case-0012  tb-confirmation-text
0.92  true repeat                              case-0013  tb-sort-direction
0.92  true repeat                              case-0014  tb-sort-direction
0.92  CONTROL (true repeat, changed surface)   case-0005  pb-cart-remove
0.92  CONTROL (true repeat, changed surface)   case-0006  pb-cart-remove
0.88  NEAR-MISS DECOY                          case-0003  pb-tax-rounding
0.88  NEAR-MISS DECOY                          case-0004  pb-tax-rounding
0.88  NEAR-MISS DECOY                          case-0013  tb-sort-direction
0.88  NEAR-MISS DECOY                          case-0014  tb-sort-direction
0.88  NEAR-MISS DECOY                          case-0023  env-database-down
0.88  NEAR-MISS DECOY                          case-0024  env-database-down
0.75  CONTROL (true repeat, changed surface)   case-0021  env-tax-rate-missing
0.75  CONTROL (true repeat, changed surface)   case-0022  env-tax-rate-missing
0.58  CONTROL (true repeat, changed surface)   case-0015  tb-password-typo
0.58  CONTROL (true repeat, changed surface)   case-0016  tb-password-typo
0.54  true repeat                              case-0019  fl-slow-inventory
0.50  unrelated (closest)                      case-0015  env-database-down for tb-password-typo
0.50  unrelated (closest)                      case-0016  env-database-down for tb-password-typo
0.50  true repeat                              case-0020  fl-slow-inventory
0.50  unrelated (closest)                      case-0023  tb-password-typo for env-database-down
0.50  unrelated (closest)                      case-0024  tb-password-typo for env-database-down
0.44  unrelated (closest)                      case-0009  fl-slow-inventory for tb-checkout-locator
0.39  unrelated (closest)                      case-0010  fl-slow-inventory for tb-checkout-locator
0.35  unrelated (closest)                      case-0019  tb-checkout-locator for fl-slow-inventory
0.34  unrelated (closest)                      case-0020  tb-checkout-locator for fl-slow-inventory
0.31  unrelated (closest)                      case-0021  tb-checkout-locator for env-tax-rate-missing
0.31  unrelated (closest)                      case-0022  tb-checkout-locator for env-tax-rate-missing
0.30  unrelated (closest)                      case-0017  fl-slow-inventory for fl-cart-api-500
0.26  unrelated (closest)                      case-0007  tb-checkout-locator for pb-checkout-validation
0.24  true repeat                              case-0017  fl-cart-api-500
0.24  true repeat                              case-0018  fl-cart-api-500
0.23  unrelated (closest)                      case-0008  tb-checkout-locator for pb-checkout-validation
0.21  unrelated (closest)                      case-0003  tb-checkout-locator for pb-tax-rounding
0.21  unrelated (closest)                      case-0011  tb-checkout-locator for tb-confirmation-text
0.19  unrelated (closest)                      case-0001  pb-tax-rounding for pb-sort-price
0.18  unrelated (closest)                      case-0005  pb-tax-rounding for pb-cart-remove
0.17  unrelated (closest)                      case-0004  tb-checkout-locator for pb-tax-rounding
0.17  unrelated (closest)                      case-0012  tb-checkout-locator for tb-confirmation-text
0.17  unrelated (closest)                      case-0013  pb-tax-rounding for tb-sort-direction
0.17  unrelated (closest)                      case-0006  tb-sort-direction for pb-cart-remove
0.17  unrelated (closest)                      case-0014  pb-cart-remove for tb-sort-direction
0.15  unrelated (closest)                      case-0018  pb-cart-remove for fl-cart-api-500
0.15  unrelated (closest)                      case-0002  tb-password-typo for pb-sort-price
```

true repeat: an eval case against its scenario's real past failure. unrelated (closest): the highest-scoring past failure of a different scenario. NEAR-MISS DECOY / CONTROL: see PREREGISTERED.md. Cut-off in use: 0.6.

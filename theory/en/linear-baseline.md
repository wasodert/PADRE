# T1: Linear WLS/GLS baseline

[Русская версия](../ru/linear-baseline.md) · Status: **proved under the stated assumptions**.
Implementation IDs: `wls`, `gls` in `padre.engine`.

Let one observation window contain `T` independent repeated vectors
`y_t = B theta + mu + epsilon_t`, where `B` is an `m × d` matrix of full
column rank, `m>d`, `E[epsilon_t]=0`, and the positive definite covariance
`Cov(epsilon_t)=Sigma` is **known**. The state `theta` is constant inside
the window. There are no unmodeled physical flows, missing channels or
state bounds. Errors in different repeats are independent.

With `y_bar = T^{-1} sum_t y_t`, the generalized least-squares estimator is

`theta_hat = (B^T Sigma^{-1} B)^{-1} B^T Sigma^{-1} (y_bar - mu)`.

The inverse exists: for any nonzero `v`,
`v^T B^T Sigma^{-1} B v = (Bv)^T Sigma^{-1}(Bv)>0` by full rank and
positive definiteness. Substituting `E[y_bar - mu]=B theta` proves
`E[theta_hat]=theta`. Since `Cov(y_bar)=Sigma/T`, multiplication on both
sides gives

`Cov(theta_hat) = (B^T Sigma^{-1} B)^{-1}/T`.

The returned reconciled channel vector is `x_hat=B theta_hat`; hence
`Cov(x_hat)=B (B^T Sigma^{-1} B)^{-1} B^T/T`, and all linear constraints
in the left null space of `B` hold exactly in exact arithmetic. For
`Sigma=diag(sigma_1^2,...,sigma_m^2)`, this is WLS. Under Gaussian errors
with known `mu` and `Sigma`, the expression also maximizes the likelihood.

**Boundary of T1.** The implemented `wls` optionally estimates `mu` and
diagonal scale from reference errors; `gls` estimates/shrinks covariance.
Their **plug-in** finite-sample distributions are not the known-parameter
claim above. Bias correction uncertainty and covariance estimation require
separate derivations. The implemented Huber estimate has no consistency,
influence-function, breakdown-point, or confidence-interval theorem here.
Nor does T1 show that the experimental controller lowers RMSE.

# Related open tools and repository patterns

[Русская версия](../ru/ecosystem.md)

PADRE is **not the first open-source process data reconciliation tool**.
Related projects should be rechecked at each comparison or paper submission:

| Project | Relevant capability | PADRE integration/comparison question |
|---|---|---|
| [IDAES data reconciliation workflow](https://idaes-pse.readthedocs.io/en/2.9.0/how_to_guides/workflow/data_rec_parmest.html) and [boiler example](https://idaes.github.io/examples-pse/1.7.0/tutorials/advanced/data_recon_and_parameter_estimation/boiler_flowsheet_recon_doc.html) | Open process models and workflows; an example maps CSV tags/units to model variables | Can a model adapter preserve units and constraints while evaluating alternative error models on the same observations? |
| [Pyomo](https://github.com/Pyomo/pyomo) | Algebraic modeling and optimization foundation used by IDAES | Is a solver/model adapter preferable to reimplementing general nonlinear optimization? |
| [FlowMeter](https://github.com/sommaa/FlowMeter) | Open industrial time-series GUI and constrained least-squares reconciliation | Compare equivalent WLS formulations, constraints, uncertainty inputs and output diagnostics; do not compare unrelated demos |
| [PyBaMM](https://github.com/pybamm-team/PyBaMM) | Tested research software with documentation, examples and paper citation | Use as a repository-maintenance example, not as a reconciliation competitor |

PADRE's intended research distinction is the *conditional choice and failure
handling* among estimators and physical models, with explicit assumptions and
reproducible benchmarks. This is a question to test, not a superiority claim.
Avoid confusing physical process reconciliation with financial record matching
or OpenRefine-style entity reconciliation.

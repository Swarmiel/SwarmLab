# Roadmap

Research questions (open — none are presupposed to have a positive answer):

1. When can collective intelligence compensate for individual mechanical/perceptual limits?
2. How can a robot detect, estimate and correct its own errors?
3. When does sensor redundancy help, and when do correlated errors defeat it?
4. Which exploration/collection strategies perform best under which environmental conditions?
5. Can heterogeneous robots specialize? Can coordination compensate for missing sensors?
6. What are the trade-offs between performance, computation, communication, energy and robustness?
7. Can agents adapt their own strategy from observations and uncertainty?

Stages (each ends with a written design discussion *before* implementation of the next):

| Stage | Content | Status |
|---|---|---|
| 0.1 | Single robot, bounded world, static obstacles, motion errors, noisy pose sensor, open-loop square, tests, CI | done |
| 0.2 | Error detection/estimation on one robot: drift, sensor bias, state estimation (design chosen by the researcher) | next |
| 0.3 | Multiple robots; world with objects/collection zones; reference strategies (random walk, independent exploration) | planned |
| 0.4 | Metrics at scale: Monte Carlo harness, parameter sweeps, ablations, train/test environment split | planned |
| 0.5 | Communication model (latency, loss) and first coordination strategies, after a written analysis of their properties | planned |
| later | Heterogeneity, specialization, adaptive strategy selection, failure-boundary analysis | open |

Order and scope are revisable as results come in.

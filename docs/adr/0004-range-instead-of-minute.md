# 4. Predict a range, and measure it

**Decision.** Every arrival has an earliest, expected and latest time, aiming to contain 80 % of real arrivals. The service stores predictions, compares them with observed arrivals and publishes error, baseline error and coverage.

**Why.** A wrong exact minute destroys trust. A simple statistical model with a measured error beats an unmeasured complex one.

**Cost.** The fleet is simulated, so the published accuracy describes the simulation, not Quito traffic. The interface says so.

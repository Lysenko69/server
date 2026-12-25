"""Far-field conditions for a given Mach number at constant unit Reynolds number."""

GAMMA = 1.4
R = 287.0              # J/(kg K)
RE_PER_M = 8.202e6     # Reynolds number per metre (NASA TN D-7069)

def farfield1(mach, T0=None):
    """Return static pressure [Pa], static temperature [K] and viscosity [Pa s].

    T0 is the total temperature [K]. The defaults are assumed tunnel values:
    322 K (transonic, M <= 1.3) and 338.7 K (supersonic).
    """
    if mach <= 0:
        raise ValueError("Mach number must be positive")
    if T0 is None:
        T0 = 322.0 if mach <= 1.3 else 338.7

    T = T0 / (1 + (GAMMA - 1) / 2 * mach**2)
    mu = 1.716e-5 * (T / 273.15) ** 1.5 * (273.15 + 110.4) / (T + 110.4)
    u = mach * (GAMMA * R * T)**0.5
    rho = RE_PER_M * mu / u    
    p = rho * R * T
    return p, T, mu

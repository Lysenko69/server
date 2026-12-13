from run_case import run_case

# ---- sweep settings (start, end and step are all included in the sweep)
RPM_START, RPM_END, RPM_STEP = 35500, 39500,2000
MDOT_START, MDOT_END, MDOT_STEP = 0.18, 0.26, 0.02


def sweep_values(start, end, step):
    """start, start+step, ... up to and including end."""
    n = int(round((end - start) / step)) + 1
    return [round(start + i * step, 6) for i in range(n)]


rpms = sweep_values(RPM_START, RPM_END, RPM_STEP)
mdots = sweep_values(MDOT_START, MDOT_END, MDOT_STEP)
cases = [(rpm, mdot) for rpm in rpms for mdot in mdots]
print(f"rpm:  {rpms}\nmdot: {mdots}\n{len(cases)} cases")

failed = []
for i, (rpm, mdot) in enumerate(cases, 1):
    print(f"\n=== Case {i}/{len(cases)}: rpm={rpm}, mdot={mdot} ===")
    try:
        run_case(rpm, mdot)
    except Exception as e:
        print(f"Case rpm={rpm}, mdot={mdot} failed: {e}")
        failed.append((rpm, mdot))

print(f"\nFinished: {len(cases) - len(failed)} ok, {len(failed)} failed")
for rpm, mdot in failed:
    print(f"  failed: rpm={rpm}, mdot={mdot}")

# for rpm in [35500,37500,39500]:
#     for mdot in [0.18, 0.20, 0.25]:
#         try:
#             run_case(rpm, mdot)
#         except Exception as e:
#             print(f"Case rpm={rpm}, mdot={mdot} failed: {e}")
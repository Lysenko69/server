import fluent_setup
import ansys.fluent.core as pyfluent

solver_session = pyfluent.launch_fluent(
    product_version="252",
    mode="solver",
    precision="double",
    processor_count=4,
    cleanup_on_exit=False
)

print(solver_session.health_check.check_health())

solver_session.exit()
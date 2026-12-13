#include "udf.h"
 
#define amplitude 0.05
#define angular_frq 100

DEFINE_CG_MOTION(y_oscillating_motion, thread, linear_vel, cg_omega, time, dtime)
{
    real y_vel;

    y_vel = - amplitude * angular_frq * sin(angular_frq*time  - 1.570796327);

    linear_vel[0] = 0.0;
    linear_vel[1] = y_vel;
    linear_vel[2] = 0.0;

    cg_omega[0] = 0.0;
    cg_omega[1] = 0.0;
    cg_omega[2] = 0.0;
}

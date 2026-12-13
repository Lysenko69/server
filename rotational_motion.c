#include "udf.h"
 
#define freq 2
#define deg_displacement 15
#define angular_frq 2.0*M_PI*freq
#define max_dis deg_displacement*M_PI/180
 
DEFINE_CG_MOTION(rotational_motion, thread, linear_vel, cg_omega, time, dtime)
{
    real angular_vel;
 
    angular_vel = max_dis * angular_frq * cos(angular_frq*time);
 
    linear_vel[0] = 0.0;
    linear_vel[1] = 0.0;
    linear_vel[2] = 0.0;
 
    cg_omega[0] = 0.0;
    cg_omega[1] = 0.0;
    cg_omega[2] = angular_vel;
}

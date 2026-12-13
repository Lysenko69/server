/* This file generated automatically. */
/*          Do not modify.            */
#include "udf.h"
#include "prop.h"
#include "dpm.h"
extern DEFINE_CG_MOTION(y_oscillating_motion, thread, linear_vel, cg_omega, time, dtime);
UDF_Data udf_data[] = {
{"y_oscillating_motion", (void (*)(void))y_oscillating_motion, UDF_TYPE_CG_MOTION},
};
int n_udf_data = sizeof(udf_data)/sizeof(UDF_Data);
#include "version.h"
void UDF_Inquire_Release(int *major, int *minor, int *revision)
{
  *major = RampantReleaseMajor;
  *minor = RampantReleaseMinor;
  *revision = RampantReleaseRevision;
}

/* lesson_power_monitor.c - teaching DEFINE_ADJUST for Fluent-ICP-Learning-Lab.
 *
 * What it does
 *   1. Loops over interior cells of every fluid thread.
 *   2. Reconstructs the physical (full 2*pi) cell volume:
 *        dv = TWO_PI * C_VOLUME(c, t)
 *      In 2D axisymmetric Fluent, C_VOLUME() as seen by a UDF is the
 *      full-ring volume divided by 2*pi. Multiply by 2*pi exactly once
 *      when you integrate by yourself.
 *   3. Integrates q''' * dv and appends one line per call to lesson_power.csv.
 *
 * Hook: User-Defined -> Function Hooks -> Adjust -> lesson_integrate_power::libudf
 *       (read-only monitor; it changes no flow variable).
 *
 * Expected: volume ~= 2.51327e-4 m^3, power ~= 50.000000 W
 *           (or 100.000000 W if HEAT_PER_VOLUME below is doubled).
 */
#include "udf.h"
#include <stdio.h>

#define HEAT_PER_VOLUME 198943.6789
#define TWO_PI 6.283185307179586

DEFINE_ADJUST(lesson_integrate_power, d)
{
#if !RP_HOST
    Thread *t;
    cell_t c;
    real dv;
    double power = 0.0;
    double vol = 0.0;
    static int call_count = 0;
    FILE *fp;

    thread_loop_c(t, d)
    {
        if (!FLUID_THREAD_P(t)) continue;
        begin_c_loop_int(c, t)
        {
            dv = (real)(TWO_PI * C_VOLUME(c, t));
            vol += (double)dv;
            power += (double)HEAT_PER_VOLUME * (double)dv;
        }
        end_c_loop_int(c, t)
    }

    call_count++;
    fp = fopen("lesson_power.csv", "a");
    if (fp != NULL)
    {
        fseek(fp, 0, SEEK_END);
        if (ftell(fp) == 0)
            fprintf(fp, "call,volume_m3,power_W\n");
        fprintf(fp, "%d,%.9e,%.6f\n", call_count, vol, power);
        fclose(fp);
    }
    if (call_count == 1 || call_count % 50 == 0)
        Message0("[lesson] V=%.6e m3  P=%.6f W\n", vol, power);
#endif
}
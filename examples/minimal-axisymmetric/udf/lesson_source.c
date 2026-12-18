/* lesson_source.c - minimal teaching UDF for Fluent-ICP-Learning-Lab.
 *
 * Purpose : constant volumetric heat source in the energy equation.
 * Geometry: 2D axisymmetric tube, x in [0, 0.2] m, r in [0, 0.02] m.
 *           Physical volume V = pi * R^2 * L = 2.5132741229e-4 m^3.
 * Power   : Q = 50 W  ->  q''' = Q / V = 198943.6789 W/m^3.
 *
 * Use     : Compiled UDF -> Build -> Load.
 *           Cell Zone Conditions -> Fluid -> Source Terms -> Energy.
 *
 * Note    : ASCII only (no Chinese comments), so MSVC encoding settings
 *           cannot break the build. dS[eqn] = 0 keeps the source explicit.
 */
#include "udf.h"

#define HEAT_PER_VOLUME 198943.6789

DEFINE_SOURCE(lesson_heat_source, c, t, dS, eqn)
{
    dS[eqn] = 0.0;
    return HEAT_PER_VOLUME;
}
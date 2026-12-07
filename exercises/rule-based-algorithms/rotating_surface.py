# Grasshopper Python 3 inputs:
#   base_axis: Curve input, drawn through the center of the hanging form
#   turns: number of full rotations along the axis
#   radius: mean distance from the axis to the band
#   band_width: approximate band width at the middle
#   ruffle_size: radial depth of secondary folds
#   ruffle_spacing: distance between secondary folds across the band
#   end_taper: fraction of axis length used to taper each end (0-0.45)
#   taper_power: taper profile, about 0.5-1.5
#   start_angle: rotation offset in degrees
#   axis_samples: subdivisions along the axis
#   width_samples: subdivisions across the band
# Output:
#   a: rotating Rhino.Geometry.Mesh

import importlib
import cdf.hyperbolic_surface as hyperbolic_surface

importlib.reload(hyperbolic_surface)

a = hyperbolic_surface.create_rotating_crochet_surface(
    base_axis=base_axis,
    turns=turns,
    radius=radius,
    band_width=band_width,
    ruffle_size=ruffle_size,
    ruffle_spacing=ruffle_spacing,
    end_taper=end_taper,
    taper_power=taper_power,
    start_angle=start_angle,
    axis_samples=axis_samples,
    width_samples=width_samples,
)

# Grasshopper Python 3 inputs:
#   backbone: Curve input (the initial row/path)
#   rows: integer slider (number of growth rows; minimum 1)
#   row_spacing: float slider (distance between successive rows)
#   initial_stitches: integer slider (stitches in the initial row; minimum 2)
#   growth_factor: float slider (stitch-count multiplier per row; 1 or greater)
#   ruffle_size: float slider (growth-driven ruffle scale; 0 or greater)
#   ruffle_spacing: float slider (distance between wave peaks along each row)
#   curl_radius: float slider (distance the form curls around the guide curve)
#   curl_turns: float slider (rotations along the guide curve)
#   samples: integer slider (mesh samples along backbone; minimum 3)
# Output:
#   a: Rhino.Geometry.Mesh

import importlib
import cdf.hyperbolic_surface as hyperbolic_surface

importlib.reload(hyperbolic_surface)

a = hyperbolic_surface.create_hyperbolic_surface(
    backbone=backbone,
    rows=rows,
    row_spacing=row_spacing,
    initial_stitches=initial_stitches,
    growth_factor=growth_factor,
    ruffle_size=ruffle_size,
    ruffle_spacing=ruffle_spacing,
    curl_radius=curl_radius,
    curl_turns=curl_turns,
    samples=samples,
)

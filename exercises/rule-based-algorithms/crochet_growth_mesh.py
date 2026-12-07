# Grasshopper Python 3 inputs:
#   starting_stitches: integer, minimum 3
#   growth_rows: integer, additional rows after the starting ring
#   increase_rate: expected stitches added per existing stitch per row
#   stitch_width: target circumferential stitch length
#   row_spacing: target distance between growth rows
#   regional_variation: 0-1, magnitude of seeded regional growth differences
#   variation_scale: integer, broad-to-fine angular variation frequency
#   seed: integer, reproducible growth pattern
#   edge_curl_bias: 0-1, slight inward/upward bias on the free edge
#   max_vertices: integer safety limit for the generated mesh
# Outputs:
#   a: initial mesh
#   b: stretch spring lines
#   c: stretch rest lengths
#   d/e/f/g: hinge edge and opposite-tip points
#   h: closed growth-row curves
#   i: stitch counts per ring
#   j: center anchor point
#   k: outer boundary points
#   l: flat outer radius estimate
#   m: mesh topology report

import importlib
import cdf.algorithms as algorithms

importlib.reload(algorithms)

(a, b, c, d, e, f, g, h, i, j, k, l, m) = algorithms.create_crochet_growth_mesh(
    starting_stitches=starting_stitches,
    growth_rows=growth_rows,
    increase_rate=increase_rate,
    stitch_width=stitch_width,
    row_spacing=row_spacing,
    regional_variation=regional_variation,
    variation_scale=variation_scale,
    seed=seed,
    edge_curl_bias=edge_curl_bias,
    max_vertices=max_vertices,
)

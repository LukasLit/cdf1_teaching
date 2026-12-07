# Grasshopper Python 3 inputs:
#   mesh: the relaxed mesh from Construct Mesh
#   display_subdivision: integer slider, 0-2
# Output:
#   a: display-only refined mesh

import importlib
import cdf.algorithms as algorithms

importlib.reload(algorithms)

a = algorithms.subdivide_crochet_display_mesh(
    mesh,
    levels=display_subdivision,
)

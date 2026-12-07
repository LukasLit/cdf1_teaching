# Hyperbolic Crochet Making from Pseudo Code

Pick **one** of the two examples below and follow its pseudocode, stitch by stitch, to actually crochet the piece.

For instructions on specific crochet techniques referenced in the pseudocode (slipknot, chain stitch, slipstitch, double crochet, turning work, etc.), watch the videos here:
[Crochet technique videos (Google Drive)](https://drive.google.com/drive/folders/1fw-1CDxeuUIQ1zDhzpR52ZHCn_w4t_O_?usp=sharing)

## Rotating ribbon around a base axis

The attached reference is approached as a **single open, twisted band** around
a center axis. Its centerline curve determines the path, `turns` rotates the
band around the curve, and an end envelope tapers it into a hanging spindle.
`ruffle_size` and `ruffle_spacing` add smaller folds across the band. This is
an editable surface approximation, not a yarn simulation or a claim about the
reference's exact construction.

1. In Rhino, draw a smooth, open curve along the hanging form's centerline.
   A straight vertical curve is a good starting axis; a bent curve makes the
   twist follow that bend.
2. In Grasshopper, add a **Python 3 Script** component. Add inputs named
   `base_axis`, `turns`, `radius`, `band_width`, `ruffle_size`,
   `ruffle_spacing`, `end_taper`, `taper_power`, `start_angle`,
   `axis_samples`, and `width_samples`. Set `base_axis`'s type hint to
   **Curve**. Create output `a`.
3. Add the repository's `src` folder to the Python 3 component's module search
   paths (see [Setting up Rhino/Grasshopper](../../README.md#setting-up-rhinograsshopper)).
   Paste [rotating_surface.py](./rotating_surface.py) into the editor.
4. Start with an axis about 15 model units long and these slider values:

   | Input | Start | Suggested range |
   | --- | ---: | ---: |
   | `turns` | 4 | 1-7 |
   | `radius` | 1.0 | 0.3-3 |
   | `band_width` | 2.2 | 0.5-4 |
   | `ruffle_size` | 0.2 | 0-0.7 |
   | `ruffle_spacing` | 1.1 | 0.4-2.5 |
   | `end_taper` | 0.18 | 0-0.4 |
   | `taper_power` | 0.65 | 0.4-1.5 |
   | `start_angle` | 0 | -180-180 degrees |
   | `axis_samples` | 180 | 80-320 |
   | `width_samples` | 56 | 24-100 |

Increase `turns` for more complete rotations along the axis. Increase
`band_width` for broader overlapping lobes. `radius` sets the average offset
from the axis, while `ruffle_size` sets secondary fold depth and
`ruffle_spacing` their spacing across the band. Raise `axis_samples` and
`width_samples` only after the silhouette is working. The mesh remains an open
band; it does not include yarn thickness or self-collision, so tight turns and
large widths may intersect. Preview the overall shape before adding any
stitch detail.

---

## Create a hyperbolic surface in Grasshopper

Start with a smooth curve in Rhino to define the initial row of a larger
surface. Each following row increases the stitch count by `growth_factor`;
the excess is represented by deeper ruffles in a continuous mesh. `ruffle_size`
scales their depth, while `ruffle_spacing` controls the distance between peaks
along each row. `curl_radius` and `curl_turns` wind the sheet around the guide
curve's changing local axes. This is a growth-driven surface approximation,
not a simulation of individual yarn loops.

1. In Rhino 8, draw a smooth 3D curve through the centers of the large curls.
   A straight curve creates a regular coil; a bending 3D curve changes the
   local curl axes along the form.
2. In Grasshopper, add a **Python 3 Script** component.
3. Add inputs named `backbone`, `rows`, `row_spacing`, `initial_stitches`,
   `growth_factor`, `ruffle_size`, `ruffle_spacing`, `curl_radius`,
   `curl_turns`, and `samples`. Set `backbone`'s type hint to **Curve**.
4. Connect the Rhino curve to `backbone`, then add sliders to the remaining
   inputs. Use integer sliders for `rows`, `initial_stitches`, and `samples`.
   Try rows `24`, row spacing `0.5`, initial stitches `16`, growth factor `1.1`,
   ruffle size `1`, ruffle spacing `12`, curl radius `2`, curl turns `2`, and
   samples `240` as a starting point.
5. Add the repository's `src` folder to the Python 3 component's module search
   paths (see [Setting up Rhino/Grasshopper](../../README.md#setting-up-rhinograsshopper)).
   Copy [hyperbolic_surface.py](./hyperbolic_surface.py) into the component's
   editor. The generated mesh appears at output `a`.

Increase `growth_factor` to increase the stitch count more rapidly across
successive rows, increase `ruffle_size` for deeper waves, and increase
`curl_turns` for more rotations around the guide curve. Increase `curl_radius`
for wider curls. A factor of `3` triples the stitch count at every growth row
and is likely too aggressive for a first preview; try values around `1.05` to
`1.2`. Decrease `ruffle_spacing` for more closely spaced waves. The script
automatically raises `samples` when needed to keep at least 8 mesh samples per
wave.

---

## Growth-and-relaxation cluster

This version separates **growth** from **relaxation**. The builder inserts
actual stitch vertices in successive concentric rows, and zipper-triangulates
the connections between rows with different stitch counts. Its seeded smooth
angular field varies the increase rate by region. The center fan makes one
connected disk with one outer free boundary; it is a useful modelling
assumption, not a topology established by the photograph.

The Python function builds the initial mesh and the line/point data for
Kangaroo goals. Kangaroo is a visible, separate stage: stretch goals preserve
the stitch metric, hinge goals resist bending, and the confinement sphere
limits expansion without forcing every vertex onto its surface. The initial
out-of-plane offsets only seed the relaxation; they do not prescribe the
final folds. This is a crochet-inspired growth model, not a constant-negative-
Gaussian-curvature surface.

### Required software and wrapper

Use Rhino 8, its **Python 3 Script** component, and **Kangaroo 2**. The
GrasshopperDocs component names below are documented for Kangaroo 2, but the
repository cannot verify that Kangaroo is installed in your Rhino instance.
Check that its components appear in Grasshopper before building the solver.
The mesh builder itself uses `cdf.algorithms` from the repository's `src`
folder; add that folder to Python 3's module search paths as described above.

Create a Python 3 Script component, add the inputs listed in the wrapper
comments, and set them to **List Access** only where noted below. Paste
[crochet_growth_mesh.py](./crochet_growth_mesh.py) into its editor. Create
outputs `a` through `m` to match the script comments. The wrapper is only an
import-and-call script; the growth and mesh logic remains in
`cdf.algorithms`.

Try these inputs first:

| Input | Start | Practical range |
| --- | ---: | ---: |
| `starting_stitches` | 12 | 6-32 |
| `growth_rows` | 12 | 4-24 |
| `increase_rate` | 0.18 | 0-0.45 |
| `stitch_width` | 1.0 | 0.5-2.0 |
| `row_spacing` | 0.8 | 0.4-1.6 |
| `regional_variation` | 0.35 | 0-0.8 |
| `variation_scale` | 1 | 1-5 |
| `seed` | 17 | any integer |
| `edge_curl_bias` | 0 | 0-0.6 |
| `max_vertices` | 6000 | 1000-10000 |

`increase_rate` is the expected number of added stitches per old stitch in
each new row; it does not mean a multiplier. More starting stitches, more
growth rows, or a higher increase rate adds material. Raising `stitch_width`
increases the preferred circumference; raising `row_spacing` increases the
preferred distance between rows. `regional_variation` changes how unevenly
stitches are added, while `variation_scale` raises the angular frequency from
broad to finer regional changes. The seed reproduces the same field.
`edge_curl_bias` only offsets the initial free edge slightly inward/upward; it
does not create a yarn-thick rolled lip. The builder reports if its safety
limit truncates growth.

### Canvas: inputs → growth → mesh → relaxation → preview

1. **Growth / mesh.** The Python component outputs:
   - `a`: initial mesh; `h`: closed growth-row curves; `i`: stitch count per
     ring; `m`: validity/connectivity/naked-edge report.
   - `b` and `c`: stretch spring lines and their corresponding rest lengths.
   - `d`, `e`, `f`, `g`: hinge edge start/end and the two opposite face points.
   - `j`: center point; `k`: outer-boundary points; `l`: flat-radius estimate.
2. **Deconstruct and preserve topology.** Connect `a` to **Deconstruct Mesh**.
   Keep its vertex and face lists on one path; do not graft one independently
   of the other. The mesh contains triangles connecting unequal row counts
   using a cyclic zipper rule. Do not make a separate ring mesh for each row.
3. **Stretch resistance.** Add Kangaroo 2 **Length(Line)**. Connect `b` to
   `Line`, `c` to `Length`, and a stretch-strength slider to `Strength`.
   Keep `b` and `c` as corresponding flat lists; do not graft either list.
   Suggested strength: `1`.
4. **Bending and local fold limiting.** Add **Hinge** and **No Fold Through**.
   Connect `d/e/f/g` to each component's `FoldStart`, `FoldEnd`, `Tip1`, and
   `Tip2` inputs, and set their `Strength` sliders separately. Leave Hinge's
   optional `RestAngle` empty so it uses the initial angle. Start with Hinge
   strength `0.15` and No Fold Through `1`. Keep all four point lists aligned;
   do not graft them.
5. **Center and confinement.** Add **Anchor** for `j` (target omitted; strength
   around `100`). Create a closed spherical mesh cage centered on `j`, using
   radius `l * 0.65` as a starting point, and connect it with the original
   deconstructed mesh vertices to **Solid Point Collide**. Set `Interior` to
   `True`, `Unidirectional` to `True`, and use a modest strength (start at
   `1`). This is a one-sided cage: points are kept inside it, not attracted to
   its surface. It constrains compactness but does not make the entire mesh
   spherical.
6. **Optional vertex collision.** Add **Sphere Collide** with the same
   original mesh vertices, `Radius = collision_distance / 2`, and a low
   starting strength around `1`. Treat `collision_distance` as approximate
   fabric thickness. This is vertex-sphere collision only. It can miss
   edge-edge or face-face intersections; **No Fold Through** limits local
   adjacent-face folding but is not a global self-intersection solver.
7. **Solve.** Merge the outputs of the goals into **Kangaroo Solver**. Turn
   `On` on, and use a **Button** connected to `Reset` after changing growth
   or rest lengths; let the button return to false after the reset.
   The standard Kangaroo Solver uses convergence controls rather than a fixed
   iteration-count input. For stepped iteration control, use **Step Solver**:
   set `SubIterations` to a slider (start at `100`), `Momentum` off,
   `Animate` on, and refresh the component to advance. Turn `Animate` off to
   reset it.
8. **Rebuild and preview.** Connect solver output `V` and the original face
   list from **Deconstruct Mesh** to **Construct Mesh**. This reconstructs the
   relaxed mesh with the same topology. Preview `h` as the actual growth rows.
   To show a subset of rows, connect `h` to **Sub List** and use **Construct
   Domain** from index `0` to a slider `0-12`. Turn row-curve preview on/off
   from the component's preview setting.
9. **Display subdivision.** Only after Kangaroo, add a second Python 3 Script
   component with inputs `mesh` and `display_subdivision`, and output `a`.
   Connect the mesh from **Construct Mesh** to `mesh`, set subdivision to
   `0-2`, and paste [crochet_display_refine.py](./crochet_display_refine.py).
   This Loop-subdivides a display copy; do not connect its output back to
   Kangaroo, growth, or row curves.

For aligned point/line lists, use one flat list on one path. If your Grasshopper
version produces an unexpected tree, flatten each *corresponding group*
(`b/c`, or `d/e/f/g`) consistently; do not graft individual lists. The Python
outputs `h`, `i`, and `k` are one list per data item, not one branch per
stitch. The subdivision level controls display detail only, not growth or
simulation.

### Three starting presets

Keep `stitch_width=1`, `row_spacing=0.8`, `seed=17`, and `max_vertices=6000`;
vary the other controls and tune the cage radius and strengths by eye.

| Preset | Growth rows | Increase rate | Regional variation | Scale | Hinge | Cage radius |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Open, gently curled | 9 | 0.08 | 0.20 | 1 | 0.25 | `l * 0.9` |
| Compact, broad folds | 12 | 0.18 | 0.35 | 1 | 0.15 | `l * 0.65` |
| Strong growth, secondary folds | 14 | 0.28 | 0.45 | 2 | 0.10 | `l * 0.55` |

These are starting points, not guaranteed fold counts. Higher bending
resistance discourages tiny wrinkles and favors broader folds; regional
differences make lobes unequal; a smaller cage makes compaction more likely
but can over-compress the openings. If the solver is unstable, first lower
`increase_rate`, enlarge the cage, disable optional collisions, and reset.
If the form stays nearly flat, increase growth or reduce bending gradually.

The builder checks Rhino mesh validity, one connected component, and one naked
boundary loop. It does not test intersections between non-adjacent edges or
faces, nor can this repository validate solver stability or appearance inside
your Rhino/Kangaroo installation. Refine the overall silhouette first; add
stitch detail only after the relaxed shape is working. There is no yarn-loop
geometry in this first model.

---

## Example 1: Pseudosphere

![Pseudosphere](pseudosphere.png)

```
PROCEDURE CrochetPseudosphere()
    // 1. Start and make a base line
    current_layer = 0
    CALL make_a_starting_slipknot() // go to video for instructions

    FOR index = 1 TO 4
        CALL make_a_chain_stitch() // go to video for instructions
    END FOR

    // 2. Join to the first stitch to make a ring
    CALL make_a_slipstitch_to_first_chain()  // go to video for instructions

    // 3. Make 12 double crochets into the ring center
    current_stitches_in_round = 0
    FOR i = 1 TO 12
        CALL double_crochet_into_the_ring_center()
        current_stitches_in_round = current_stitches_in_round + 1
    END FOR
    current_layer = current_layer + 1

    // 4. Hyperbolic expansion in spiral: Make 3x double crochet to each stitch
    continue_pattern = TRUE
    WHILE continue_pattern = TRUE DO
        FOR s = 1 TO current_stitches_in_round
            FOR k = 1 TO 3
                CALL double_crochet_to_stitch() // go to video for instructions
            END FOR
        END FOR
        current_stitches_in_round = current_stitches_in_round * 3
        current_layer = current_layer + 1

        continue_pattern = check_if_continue()
    END WHILE

    CALL finish_pattern() // go to video for instructions 

END PROCEDURE
```

---

## Example 2: Hyperbolic Surface Ornament

![Hyperbolic surface](hyperbolic.png)

```
PROCEDURE CrochetHyperbolicSurfaceOrnament()
    // 1. Start and make base line
    current_layer = 0
    CALL make_a_starting_slipknot() // go to video for instructions

    current_stitches_in_line = 0
    FOR i = 1 TO 16
        CALL make_a_chain_stitch() // go to video for instructions
        current_stitches_in_line = current_stitches_in_line +1
    END FOR

    // 2. Hyperbolic expansion in rows: Make 2x double crochet to each stitch
    row_count = 3
    FOR r = 1 TO row_count
        FOR s = 1 TO current_stitches_in_line
            FOR k = 1 TO 2
                CALL double_crochet_in_line()
            END FOR
        END FOR
        current_stitches_in_line = current_stitches_in_line * 2
        current_layer = current_layer + 1

        CALL turn_work() 
    END FOR

    CALL finish_pattern()// go to video for instructions
    
END PROCEDURE
```

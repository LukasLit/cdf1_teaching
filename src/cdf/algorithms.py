"""
Geometry basics -- reusable Rhino.Geometry functions for Grasshopper.

Adding a new function with Copilot
-----------------------------------
1. Open this file and select this chat model, then ask Copilot something like:
   "Add a function here, all in Rhino geometry, that builds a <your shape/idea>.
   Follow the same style as create_cone / create_fractal_tree (defaults for
   optional inputs, a docstring listing params, return a Rhino.Geometry object)."
2. Once the function is added, ask Copilot:
   "Give me the Python code to use this function in a Grasshopper GHPython 3
   component, importing it from computational_design_and_fabrication."
3. Copy the snippet Copilot gives you into a GHPython component, wire up the
   inputs as sliders/panels, and set the output variable (e.g. `a`).
"""

import math
import Rhino.Geometry as rg
import random

def create_fractal_tree(
    base_point=None,
    base_plane=None,
    length=10.0,
    angle=25.0,
    length_factor=0.7,
    depth=8,
    branch_count=2,
):
    """
    Build a fractal (recursively branching) tree as a list of line segments.

    base_point    : Rhino.Geometry.Point3d -- start point of the trunk
    base_plane    : Rhino.Geometry.Plane   -- plane whose YAxis is the trunk
                     direction and ZAxis is the branching rotation axis
    length        : float -- trunk length
    angle         : float -- angle in degrees between sibling branches
    length_factor : float -- length multiplier applied at each new generation
    depth         : int   -- number of recursive branching generations
    branch_count  : int   -- number of branches spawned at each node

    Returns a list of Rhino.Geometry.Line.
    """
    if base_point is None:
        base_point = rg.Point3d(0, 0, 0)
    if base_plane is None:
        base_plane = rg.Plane.WorldXY

    lines = []

    def _grow(start, direction, branch_length, remaining_depth):
        if remaining_depth <= 0 or branch_length <= 1e-6:
            return

        end = start + direction * branch_length
        lines.append(rg.Line(start, end))

        if branch_count <= 1:
            offsets = [0.0]
        else:
            span = angle * (branch_count - 1)
            offsets = [-span / 2.0 + i * angle for i in range(branch_count)]

        for offset in offsets:
            rotated_direction = rg.Vector3d(direction)
            rotated_direction.Rotate(math.radians(offset), base_plane.ZAxis)
            _grow(end, rotated_direction, branch_length * length_factor, remaining_depth - 1)

    _grow(base_point, base_plane.YAxis, length, depth)

    return lines


def create_crochet_pseudosphere(
    rounds=4,
    first_round=12,
    increase=3,
    base_chain=4,
    stitch_width=1.0,
    stitch_height=2.0,
    iterations=150,
    seed=1,
    max_stitches=1500,
):
    """Build a crocheted hyperbolic form ("pseudosphere") as a mesh.

    The function follows the crochet pattern step by step:
      1. a small ring made of chain stitches,
      2. a first round of double crochets into the ring,
      3. more rounds, where every stitch gets `increase` new stitches.

    Each stitch is one mesh vertex. After every new round the stitches are
    relaxed like small springs: a stitch wants to keep its width and its
    height, and two stitches cannot be in the same place. Each round has more
    stitches than a flat circle has room for, so the surface has to ruffle.

    Params:
        rounds (int): Number of rounds worked into the ring. Default 4.
            Stitch count is multiplied by `increase` every round, so keep
            this low (5 rounds with increase 3 is already 972 stitches).
        first_round (int): Stitches in the first round. Default 12.
        increase (int): New stitches worked into each stitch. Default 3.
            1 gives a tube, 2 gives soft ruffles, 3 gives dense ruffles.
        base_chain (int): Chain stitches in the starting ring. Default 4.
            Only sets the size of the hole in the middle.
        stitch_width (float): Width of one stitch. Default 1.0.
        stitch_height (float): Height of one round. Default 2.0
            (a double crochet is about twice as tall as it is wide).
        iterations (int): Relaxation steps after each round. Default 150.
            More steps give a smoother result but take longer.
        seed (int): Seed for the small random offsets that let the surface
            ruffle. Same seed gives the same shape. Default 1.
        max_stitches (int): Safety limit on stitches in a single round.
            Rounds that would exceed it are skipped, so the form stops
            growing instead of freezing Rhino. Default 1500.

    Returns:
        Rhino.Geometry.Mesh: The crocheted surface. Each vertex is the top
        of one stitch, each ring of vertices is one round.
    """
    rng = random.Random(seed)

    points = []    # [x, y, z] of every stitch
    fixed = []     # True for stitches that must not move (the starting ring)
    springs = []   # (i, j, rest_length, stiffness)
    linked = set() # pairs joined by a spring, these are skipped in collision
    faces = []     # (a, b, c) vertex indices

    def add_spring(i, j, rest, stiffness):
        springs.append((i, j, rest, stiffness))
        linked.add((min(i, j), max(i, j)))

    # ------------------------------------------------------------------
    # 1 + 2. Starting ring (the joined chain). It stays fixed at the origin.
    # ------------------------------------------------------------------
    ring_radius = base_chain * stitch_width / (2.0 * math.pi)
    ring = []
    for i in range(first_round):
        angle = 2.0 * math.pi * i / first_round
        points.append([ring_radius * math.cos(angle),
                       ring_radius * math.sin(angle),
                       0.0])
        fixed.append(True)
        ring.append(i)

    # ------------------------------------------------------------------
    # Relaxation: springs keep stitch sizes, collisions keep stitches apart.
    # ------------------------------------------------------------------
    collision_distance = 0.9 * stitch_width

    def relax(steps):
        for _ in range(steps):
            # springs
            for i, j, rest, stiffness in springs:
                a = points[i]
                b = points[j]
                dx = b[0] - a[0]
                dy = b[1] - a[1]
                dz = b[2] - a[2]
                length = math.sqrt(dx * dx + dy * dy + dz * dz)
                if length < 1e-9:
                    continue
                move = stiffness * (length - rest) / length
                if fixed[i] and fixed[j]:
                    continue
                if fixed[i]:
                    b[0] -= dx * move
                    b[1] -= dy * move
                    b[2] -= dz * move
                elif fixed[j]:
                    a[0] += dx * move
                    a[1] += dy * move
                    a[2] += dz * move
                else:
                    move *= 0.5
                    a[0] += dx * move
                    a[1] += dy * move
                    a[2] += dz * move
                    b[0] -= dx * move
                    b[1] -= dy * move
                    b[2] -= dz * move

            # collisions: sort stitches into a grid, compare only neighbours
            cell = collision_distance
            grid = {}
            for index, p in enumerate(points):
                key = (int(math.floor(p[0] / cell)),
                       int(math.floor(p[1] / cell)),
                       int(math.floor(p[2] / cell)))
                grid.setdefault(key, []).append(index)

            for (cx, cy, cz), members in grid.items():
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        for oz in (-1, 0, 1):
                            others = grid.get((cx + ox, cy + oy, cz + oz))
                            if not others:
                                continue
                            for i in members:
                                for j in others:
                                    if j <= i:
                                        continue
                                    if fixed[i] and fixed[j]:
                                        continue
                                    if (i, j) in linked:
                                        continue
                                    a = points[i]
                                    b = points[j]
                                    dx = b[0] - a[0]
                                    dy = b[1] - a[1]
                                    dz = b[2] - a[2]
                                    d2 = dx * dx + dy * dy + dz * dz
                                    if d2 >= cell * cell or d2 < 1e-12:
                                        continue
                                    dist = math.sqrt(d2)
                                    push = (cell - dist) / dist
                                    if fixed[i]:
                                        b[0] += dx * push
                                        b[1] += dy * push
                                        b[2] += dz * push
                                    elif fixed[j]:
                                        a[0] -= dx * push
                                        a[1] -= dy * push
                                        a[2] -= dz * push
                                    else:
                                        push *= 0.5
                                        a[0] -= dx * push
                                        a[1] -= dy * push
                                        a[2] -= dz * push
                                        b[0] += dx * push
                                        b[1] += dy * push
                                        b[2] += dz * push

    # ------------------------------------------------------------------
    # 3 + 4. Work the rounds. Round 1 puts one stitch on each ring position,
    # every later round puts `increase` stitches into each stitch.
    # ------------------------------------------------------------------
    grow_from = {}  # stitch index -> index of the stitch it was worked into

    for round_index in range(rounds):
        per_stitch = 1 if round_index == 0 else increase
        if len(ring) * per_stitch > max_stitches:
            break  # next round would be too big, stop at the last one that fits
        new_ring = []
        children_of = []

        for parent in ring:
            p = points[parent]

            # growth direction: continue the line from grandparent to parent
            if parent in grow_from:
                g = points[grow_from[parent]]
                direction = [p[0] - g[0], p[1] - g[1], p[2] - g[2]]
            else:
                direction = [p[0], p[1], 0.0]
            size = math.sqrt(sum(c * c for c in direction)) or 1.0
            direction = [c / size for c in direction]

            children = []
            for _ in range(per_stitch):
                jitter = 0.3 * stitch_width
                points.append([
                    p[0] + direction[0] * stitch_height + rng.uniform(-jitter, jitter),
                    p[1] + direction[1] * stitch_height + rng.uniform(-jitter, jitter),
                    p[2] + direction[2] * stitch_height + rng.uniform(-jitter, jitter),
                ])
                fixed.append(False)
                child = len(points) - 1
                grow_from[child] = parent
                children.append(child)
                new_ring.append(child)
                # the post of the stitch
                add_spring(parent, child, stitch_height, 1.0)
            children_of.append(children)

        count = len(new_ring)
        for k in range(count):
            # top of the round: every stitch is one stitch_width wide
            add_spring(new_ring[k], new_ring[(k + 1) % count], stitch_width, 1.0)
            # weak spring to the stitch after next, keeps the round smooth
            if count > 4:
                add_spring(new_ring[k], new_ring[(k + 2) % count],
                           2.0 * stitch_width, 0.15)

        # faces between the old round and the new round
        parents = len(ring)
        for j in range(parents):
            children = children_of[j]
            next_parent = ring[(j + 1) % parents]
            next_child = children_of[(j + 1) % parents][0]
            for k in range(len(children) - 1):
                faces.append((ring[j], children[k], children[k + 1]))
            faces.append((ring[j], children[-1], next_child))
            faces.append((ring[j], next_child, next_parent))

        ring = new_ring
        relax(iterations)

    # ------------------------------------------------------------------
    # Build the Rhino mesh
    # ------------------------------------------------------------------
    mesh = rg.Mesh()
    for p in points:
        mesh.Vertices.Add(p[0], p[1], p[2])
    for a, b, c in faces:
        mesh.Faces.AddFace(a, b, c)
    mesh.Normals.ComputeNormals()
    mesh.Compact()
    return mesh


# RIPPLE LIGHT STUDIES -------------------------------------------------------
def create_ripple_profiles(origin=None, radius=35., opening=3., drop=12.,
                           amplitude=7., folds=7, edge_power=1.8, twist=0.,
                           secondary=.15, rings=18, samples=120, phase=0.):
    """Geometric design study, not a proof of constant negative curvature.
    Return mesh, closed section curves, rim and suspension point.
    Units follow Rhino; angles in degrees. Opening/radius describe radial extent.
    """
    origin=origin or rg.Point3d.Origin
    radius=float(radius);opening=float(opening);rings=int(rings);samples=int(samples);folds=int(folds)
    if not 0<opening<radius:raise ValueError('Opening must be smaller than radius.')
    if rings<2 or samples<max(12,folds*6):raise ValueError('Increase samples to at least six per fold.')
    mesh=rg.Mesh();curves=[]
    for j in range(rings+1):
        t=j/float(rings);r=opening+(radius-opening)*t
        pts=[]
        for i in range(samples):
            theta=2*math.pi*i/samples
            wave=folds*theta+math.radians(phase)+math.radians(twist)*t
            z=-drop*t+amplitude*t**edge_power*(math.sin(wave)+secondary*math.sin(2*wave+.5))
            p=origin+rg.Vector3d(r*math.cos(theta),r*math.sin(theta),z)
            mesh.Vertices.Add(p);pts.append(p)
        curves.append(rg.Curve.CreateInterpolatedCurve(pts+[pts[0]],3,rg.CurveKnotStyle.ChordPeriodic))
    for j in range(rings):
        for i in range(samples):
            k=(i+1)%samples;a=j*samples+i;b=j*samples+k
            mesh.Faces.AddFace(a,b,b+samples,a+samples)
    mesh.Normals.ComputeNormals();mesh.Compact()
    return mesh,curves,curves[-1],origin


def create_ripple_crochet(origin=None,radius=35.,rounds=5,first_round=18,
                          increase=2,stitch_width=1.,stitch_height=1.5,
                          iterations=50,seed=4,drop=8.):
    """Existing crochet growth + spring relaxation, scaled and draped for a lamp.
    Drop is a design deformation, not gravity simulation. Vertex limit is reported.
    Return mesh, naked-edge curves, report, and the origin center point.
    """
    origin=origin or rg.Point3d.Origin
    m=create_crochet_pseudosphere(rounds=int(rounds),first_round=int(first_round),
        increase=int(increase),base_chain=6,stitch_width=stitch_width,
        stitch_height=stitch_height,iterations=int(iterations),seed=int(seed),max_stitches=900)
    r=max(math.sqrt(p.X*p.X+p.Y*p.Y) for p in m.Vertices)
    scale=radius/max(r,1e-9)
    for i in range(m.Vertices.Count):
        p=m.Vertices[i];t=math.sqrt(p.X*p.X+p.Y*p.Y)/max(r,1e-9)
        m.Vertices.SetVertex(i,origin.X+p.X*scale,origin.Y+p.Y*scale,origin.Z+p.Z*scale-drop*t)
    m.Normals.ComputeNormals()
    naked=m.GetNakedEdges();edges=[c.ToNurbsCurve() for c in naked] if naked else []
    actual=0;count=int(first_round)
    for j in range(int(rounds)):
        candidate=count*(1 if j==0 else int(increase))
        if candidate>900:break
        actual+=1;count=candidate
    report='Rounds: %d / %d | vertices: %d | increase: %d'%(actual,int(rounds),m.Vertices.Count,int(increase))
    return m,edges,report,origin


def create_ripple_fittings(origin=None,cable_length=35.,cable_radius=.15,bulb_radius=8.,bulb_drop=2.):
    """Display geometry only; the bulb is not an actual Rhino light source."""
    origin=origin or rg.Point3d.Origin
    rail=rg.LineCurve(origin,origin+rg.Vector3d(0,0,cable_length))
    cable=rg.Brep.CreatePipe(rail,cable_radius,False,rg.PipeCapMode.Flat,True,.01,.1)
    bulb=rg.Sphere(origin-rg.Vector3d(0,0,bulb_drop),bulb_radius).ToBrep()
    return list(cable),bulb


def create_growth_rules(
    rounds=4,
    first_round=12,
    base_chain=4,
    stitch_width=1.0,
    stitch_height=2.0,
    iterations=150,
    seed=1,
    max_stitches=700,
    mode=0, increase_every=2, extra_children=1, band_rows=2,
    direction=0., sector_angle=150., launch_angle=0., gravity=0.,
    origin=None, display_scale=1.,
):
    """Generative crochet mesh: create children by local rules, then relax springs.
    mode: 0 uniform intervals, 1 alternating row bands, 2 directional sector.
    Every increase_every-th eligible parent receives extra_children additional children.
    launch_angle sets initial outward/upward growth; gravity acts during relaxation.
    Returns mesh, per-row counts, row curves and a growth/strain report.
    This discrete approximation is not a proof of constant negative curvature.
    """
    if int(increase_every)<1 or int(extra_children)<1:raise ValueError('Increase interval and extra children must be positive.')
    if int(mode) not in (0,1,2):raise ValueError('Choose mode 0, 1 or 2.')
    if rounds<1 or rounds>14 or iterations<1 or iterations>100:raise ValueError('Use 1..14 rounds and 1..100 iterations.')
    direction_degrees=direction
    origin=origin or rg.Point3d.Origin
    counts=[int(first_round)];history=[];stopped=False
    rng = random.Random(seed)

    points = []    # [x, y, z] of every stitch
    fixed = []     # True for stitches that must not move (the starting ring)
    springs = []   # (i, j, rest_length, stiffness)
    linked = set() # pairs joined by a spring, these are skipped in collision
    faces = []     # (a, b, c) vertex indices

    def add_spring(i, j, rest, stiffness):
        springs.append((i, j, rest, stiffness))
        linked.add((min(i, j), max(i, j)))

    # ------------------------------------------------------------------
    # 1 + 2. Starting ring (the joined chain). It stays fixed at the origin.
    # ------------------------------------------------------------------
    ring_radius = base_chain * stitch_width / (2.0 * math.pi)
    ring = []
    for i in range(first_round):
        angle = 2.0 * math.pi * i / first_round
        points.append([ring_radius * math.cos(angle),
                       ring_radius * math.sin(angle),
                       0.0])
        fixed.append(True)
        ring.append(i)

    # ------------------------------------------------------------------
    # Relaxation: springs keep stitch sizes, collisions keep stitches apart.
    # ------------------------------------------------------------------
    history.append(list(ring))
    collision_distance = 0.9 * stitch_width

    def relax(steps):
        for _ in range(steps):
            # Downward load, followed by spring constraints; centre ring remains fixed.
            for idx,p in enumerate(points):
                if not fixed[idx]:p[2]-=gravity*.02*stitch_height
            # springs
            for i, j, rest, stiffness in springs:
                a = points[i]
                b = points[j]
                dx = b[0] - a[0]
                dy = b[1] - a[1]
                dz = b[2] - a[2]
                length = math.sqrt(dx * dx + dy * dy + dz * dz)
                if length < 1e-9:
                    continue
                move = stiffness * (length - rest) / length
                if fixed[i] and fixed[j]:
                    continue
                if fixed[i]:
                    b[0] -= dx * move
                    b[1] -= dy * move
                    b[2] -= dz * move
                elif fixed[j]:
                    a[0] += dx * move
                    a[1] += dy * move
                    a[2] += dz * move
                else:
                    move *= 0.5
                    a[0] += dx * move
                    a[1] += dy * move
                    a[2] += dz * move
                    b[0] -= dx * move
                    b[1] -= dy * move
                    b[2] -= dz * move

            # collisions: sort stitches into a grid, compare only neighbours
            cell = collision_distance
            grid = {}
            for index, p in enumerate(points):
                key = (int(math.floor(p[0] / cell)),
                       int(math.floor(p[1] / cell)),
                       int(math.floor(p[2] / cell)))
                grid.setdefault(key, []).append(index)

            for (cx, cy, cz), members in grid.items():
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        for oz in (-1, 0, 1):
                            others = grid.get((cx + ox, cy + oy, cz + oz))
                            if not others:
                                continue
                            for i in members:
                                for j in others:
                                    if j <= i:
                                        continue
                                    if fixed[i] and fixed[j]:
                                        continue
                                    if (i, j) in linked:
                                        continue
                                    a = points[i]
                                    b = points[j]
                                    dx = b[0] - a[0]
                                    dy = b[1] - a[1]
                                    dz = b[2] - a[2]
                                    d2 = dx * dx + dy * dy + dz * dz
                                    if d2 >= cell * cell or d2 < 1e-12:
                                        continue
                                    dist = math.sqrt(d2)
                                    push = (cell - dist) / dist
                                    if fixed[i]:
                                        b[0] += dx * push
                                        b[1] += dy * push
                                        b[2] += dz * push
                                    elif fixed[j]:
                                        a[0] -= dx * push
                                        a[1] -= dy * push
                                        a[2] -= dz * push
                                    else:
                                        push *= 0.5
                                        a[0] -= dx * push
                                        a[1] -= dy * push
                                        a[2] -= dz * push
                                        b[0] += dx * push
                                        b[1] += dy * push
                                        b[2] += dz * push

    # ------------------------------------------------------------------
    # 3 + 4. Work the rounds. Round 1 puts one stitch on each ring position,
    # every later round puts `increase` stitches into each stitch.
    # ------------------------------------------------------------------
    grow_from = {}  # stitch index -> index of the stitch it was worked into

    for round_index in range(rounds):
        interval=int(increase_every)
        if int(mode)==1 and (round_index//max(1,int(band_rows)))%2==1:interval*=3
        child_counts=[]
        for parent_index,parent in enumerate(ring):
            eligible=True
            if int(mode)==2:
                theta=math.degrees(math.atan2(points[parent][1],points[parent][0]))
                delta=(theta-float(direction_degrees)+180)%360-180
                eligible=abs(delta)<=sector_angle*.5
            add=round_index>0 and eligible and parent_index%interval==0
            child_counts.append(1+(int(extra_children) if add else 0))
        if sum(child_counts)>max_stitches or len(points)+sum(child_counts)>3000:
            stopped=True
            break
        new_ring = []
        children_of = []

        for parent_index,parent in enumerate(ring):
            per_stitch=child_counts[parent_index]
            p = points[parent]

            # growth direction: continue the line from grandparent to parent
            if parent in grow_from:
                g = points[grow_from[parent]]
                direction = [p[0] - g[0], p[1] - g[1], p[2] - g[2]]
            else:
                radial=math.sqrt(p[0]*p[0]+p[1]*p[1])
                direction_vector_angle=math.radians(launch_angle)
                direction = [p[0]*math.cos(direction_vector_angle), p[1]*math.cos(direction_vector_angle),radial*math.sin(direction_vector_angle)]
            size = math.sqrt(sum(c * c for c in direction)) or 1.0
            direction = [c / size for c in direction]

            children = []
            for _ in range(per_stitch):
                jitter = 0.3 * stitch_width
                points.append([
                    p[0] + direction[0] * stitch_height + rng.uniform(-jitter, jitter),
                    p[1] + direction[1] * stitch_height + rng.uniform(-jitter, jitter),
                    p[2] + direction[2] * stitch_height + rng.uniform(-jitter, jitter),
                ])
                fixed.append(False)
                child = len(points) - 1
                grow_from[child] = parent
                children.append(child)
                new_ring.append(child)
                # the post of the stitch
                add_spring(parent, child, stitch_height, 1.0)
            children_of.append(children)

        count = len(new_ring)
        for k in range(count):
            # top of the round: every stitch is one stitch_width wide
            add_spring(new_ring[k], new_ring[(k + 1) % count], stitch_width, 1.0)
            # weak spring to the stitch after next, keeps the round smooth
            if count > 4:
                add_spring(new_ring[k], new_ring[(k + 2) % count],
                           2.0 * stitch_width, 0.15)

        # faces between the old round and the new round
        parents = len(ring)
        for j in range(parents):
            children = children_of[j]
            next_parent = ring[(j + 1) % parents]
            next_child = children_of[(j + 1) % parents][0]
            for k in range(len(children) - 1):
                faces.append((ring[j], children[k], children[k + 1]))
            faces.append((ring[j], children[-1], next_child))
            faces.append((ring[j], next_child, next_parent))

        ring = new_ring
        counts.append(len(ring));history.append(list(ring))
        relax(iterations)

    # ------------------------------------------------------------------
    # Build the Rhino mesh
    # ------------------------------------------------------------------
    mesh = rg.Mesh()
    for p in points:
        mesh.Vertices.Add(p[0], p[1], p[2])
    for a, b, c in faces:
        mesh.Faces.AddFace(a, b, c)
    mesh.Normals.ComputeNormals()
    mesh.Compact()
    strain=[]
    for i,j,rest,stiff in springs:
        if not (fixed[i] and fixed[j]):
            length=math.sqrt(sum((points[i][k]-points[j][k])**2 for k in range(3)))
            strain.append(abs(length-rest)/rest)
    curves=[]
    for row in history:
        ps=[origin+rg.Vector3d(*[display_scale*v for v in points[i]]) for i in row]
        curves.append(rg.PolylineCurve(ps+[ps[0]]))
    mesh.Transform(rg.Transform.Scale(rg.Point3d.Origin,display_scale))
    mesh.Transform(rg.Transform.Translation(rg.Vector3d(origin.X,origin.Y,origin.Z)))
    report='Rule: %s | row counts: %s | vertices: %d | mean spring strain: %.1f%% | limit reached: %s'%(
        ['uniform','alternating bands','directional sector'][int(mode)],' > '.join(map(str,counts)),mesh.Vertices.Count,100*sum(strain)/max(1,len(strain)),stopped)
    return mesh,counts,curves,report



def create_crochet_ribbon(rows=9, first_stitches=24, increase=0.22,
                          stitch_length=2.0, seed=7, iterations=350,
                          origin=None, curl_degrees=210.0, bending=0.2):
    """Grow an open crochet ribbon with added stitches and relax its edge lengths.

    Each new row has ceil(previous_count * (1 + increase)) stitches.
    The first row is fixed. Triangles connect successive unequal rows.
    This discrete spring model approximates crochet; it has no collision solver.
    Returns mesh, row curves, row colours, stitch counts and strain report.
    """
    from System.Drawing import Color
    rows = max(2, min(12, int(rows)))
    first_stitches = max(8, min(40, int(first_stitches)))
    increase = max(0.0, min(0.35, float(increase)))
    stitch_length = max(0.1, float(stitch_length))
    rng = random.Random(int(seed))
    counts = [first_stitches]
    for j in range(1, rows):
        n = int(math.ceil(counts[-1] * (1.0 + increase)))
        if sum(counts) + n > 2200: break
        counts.append(n)
    pts, offsets, faces = [], [], []
    length = (first_stitches-1)*stitch_length
    for j,n in enumerate(counts):
        offsets.append(len(pts))
        for i in range(n):
            x = length*i/(n-1)
            radius = length / math.radians(max(10.0, float(curl_degrees)))
            angle = x / radius
            radial = radius + j*stitch_length*0.85
            pts.append([radial*math.cos(angle), radial*math.sin(angle),
                        0.3*x + 0.12*j*stitch_length*math.sin(x/stitch_length*0.45)
                        + rng.uniform(-0.04,0.04)*stitch_length*j])
        if j:
            a,b = counts[j-1],n
            ia=ib=0
            while ia<a-1 or ib<b-1:
                if ib==b-1 or (ia<a-1 and (ia+1)/float(a-1)<=(ib+1)/float(b-1)):
                    faces.append((offsets[j-1]+ia, offsets[j-1]+ia+1, offsets[j]+ib));ia+=1
                else:
                    faces.append((offsets[j-1]+ia, offsets[j]+ib+1, offsets[j]+ib));ib+=1
    edges=sorted(set(tuple(sorted((f[k],f[(k+1)%3]))) for f in faces for k in range(3)))
    springs=[(a,b,stitch_length,0.65) for a,b in edges]
    for off,n in zip(offsets,counts):
        springs.extend((off+i,off+i+2,2*stitch_length,float(bending)) for i in range(n-2))
    for step in range(max(1,min(800,int(iterations)))):
        for ai,bi,target,strength in (springs if step%2==0 else reversed(springs)):
            a,b=pts[ai],pts[bi]
            dx,dy,dz=b[0]-a[0],b[1]-a[1],b[2]-a[2]
            d=math.sqrt(dx*dx+dy*dy+dz*dz)
            if d<1e-10:continue
            wa=0.0 if ai<first_stitches else 1.0
            wb=0.0 if bi<first_stitches else 1.0
            if wa+wb==0:continue
            factor=strength*(d-target)/(d*(wa+wb))
            for k,v in enumerate((dx,dy,dz)):
                a[k]+=wa*factor*v;b[k]-=wb*factor*v
    origin=origin or rg.Point3d.Origin
    points=[rg.Point3d(p[0]+origin.X,p[1]+origin.Y,p[2]+origin.Z) for p in pts]
    palette=[Color.FromArgb(17,35,91),Color.FromArgb(30,77,160),Color.FromArgb(57,139,207),Color.FromArgb(160,215,232)]
    mesh=rg.Mesh()
    for p in points:mesh.Vertices.Add(p)
    for f in faces:mesh.Faces.AddFace(*f)
    curves=[];colours=[]
    for j,n in enumerate(counts):
        colour=palette[j%len(palette)]
        for k in range(n):mesh.VertexColors.Add(colour)
        curves.append(rg.PolylineCurve(points[offsets[j]:offsets[j]+n]));colours.append(colour)
    mesh.Normals.ComputeNormals();mesh.Compact()
    strain=sum(abs(points[a].DistanceTo(points[b])/stitch_length-1) for a,b in edges)/len(edges)
    report='Open crochet ribbon | stitches per row: '+str(counts)+'\nMean edge strain: {:.1%}. No self-collision constraint.'.format(strain)
    return mesh,curves,colours,counts,report


def create_crochet_growth_mesh(
    starting_stitches=12,
    growth_rows=12,
    increase_rate=0.18,
    stitch_width=1.0,
    row_spacing=0.8,
    regional_variation=0.35,
    variation_scale=1,
    seed=17,
    edge_curl_bias=0.0,
    max_vertices=6000,
    origin=None,
):
    """Create a connected growing crochet-inspired disk and Kangaroo inputs.

    Every growth row adds zero or more stitches to each existing stitch. The
    expected additions per parent are increase_rate, modulated by a smooth,
    seeded angular field. A zipper triangulation connects rings even when
    their stitch counts differ.

    The returned mesh is the growth stage, not a relaxed result. Rest lengths
    encode stitch width and row spacing; a separate Kangaroo definition must
    relax its vertices. The center fan makes one connected disk with one outer
    boundary, rather than asserting that the reference has this topology.

    Returns:
        (mesh, stretch_lines, stretch_rest_lengths, hinge_starts, hinge_ends,
         hinge_tips1, hinge_tips2, row_curves, row_counts, anchor_point,
         outer_boundary_points, flat_outer_radius, report)
    """
    starting_stitches = int(starting_stitches)
    growth_rows = int(growth_rows)
    variation_scale = int(variation_scale)
    max_vertices = int(max_vertices)
    increase_rate = float(increase_rate)
    stitch_width = float(stitch_width)
    row_spacing = float(row_spacing)
    regional_variation = float(regional_variation)
    edge_curl_bias = float(edge_curl_bias)

    if starting_stitches < 3:
        raise ValueError("starting_stitches must be at least 3.")
    if growth_rows < 1:
        raise ValueError("growth_rows must be at least 1.")
    if increase_rate < 0.0:
        raise ValueError("increase_rate cannot be negative.")
    if stitch_width <= 0.0 or row_spacing <= 0.0:
        raise ValueError("stitch_width and row_spacing must be greater than 0.")
    if not 0.0 <= regional_variation <= 1.0:
        raise ValueError("regional_variation must be between 0 and 1.")
    if variation_scale < 1:
        raise ValueError("variation_scale must be at least 1.")
    if not 0.0 <= edge_curl_bias <= 1.0:
        raise ValueError("edge_curl_bias must be between 0 and 1.")
    if max_vertices <= starting_stitches:
        raise ValueError("max_vertices must exceed starting_stitches.")

    rng = random.Random(int(seed))
    frequencies = [variation_scale * i for i in (1, 2, 3)]
    weights = [1.0, 0.5, 0.25]
    phases = [rng.uniform(-math.pi, math.pi) for _ in frequencies]
    weight_sum = sum(weights)

    def growth_field(angle):
        return sum(
            weight * math.cos(frequency * angle + phase)
            for frequency, weight, phase in zip(frequencies, weights, phases)
        ) / weight_sum

    row_angles = [
        [2.0 * math.pi * i / starting_stitches
         for i in range(starting_stitches)]
    ]
    row_counts = [starting_stitches]
    limit_reached = False

    for row_index in range(growth_rows):
        parent_angles = row_angles[-1]
        child_angles = []
        accumulated_growth = 0.0
        for i, angle in enumerate(parent_angles):
            step = 2.0 * math.pi / len(parent_angles)
            local_factor = max(
                0.05,
                1.0 + regional_variation * growth_field(angle + 0.5 * step),
            )
            accumulated_growth += increase_rate * local_factor
            additions = int(accumulated_growth)
            accumulated_growth -= additions
            children = 1 + additions
            for child_index in range(children):
                child_angles.append(
                    angle + step * child_index / float(children)
                )

        if sum(row_counts) + len(child_angles) > max_vertices:
            limit_reached = True
            break
        row_angles.append(child_angles)
        row_counts.append(len(child_angles))

    if len(row_counts) == 1:
        raise ValueError("max_vertices is too small to create a growth row.")

    if origin is None:
        origin = rg.Point3d.Origin
    initial_radius = starting_stitches * stitch_width / (2.0 * math.pi)
    points = [rg.Point3d(origin)]
    vertex_rows = [[0]]
    vertex_ring_index = [-1]
    for row_index, angles in enumerate(row_angles):
        radius = initial_radius + row_index * row_spacing
        row = []
        for angle in angles:
            field = growth_field(angle)
            z = 0.025 * stitch_width * row_index * field
            point_radius = radius
            if row_index == len(row_angles) - 1:
                z += edge_curl_bias * stitch_width * (0.25 + 0.25 * field)
                point_radius -= edge_curl_bias * 0.2 * stitch_width * (0.5 + 0.5 * field)
            point = rg.Point3d(
                origin.X + point_radius * math.cos(angle),
                origin.Y + point_radius * math.sin(angle),
                origin.Z + z,
            )
            row.append(len(points))
            points.append(point)
            vertex_ring_index.append(row_index)
        vertex_rows.append(row)

    faces = []
    first_row = vertex_rows[1]
    for i in range(len(first_row)):
        faces.append((0, first_row[i], first_row[(i + 1) % len(first_row)]))

    for row_index in range(1, len(row_counts)):
        inner = vertex_rows[row_index]
        outer = vertex_rows[row_index + 1]
        inner_angles = row_angles[row_index - 1]
        outer_angles = row_angles[row_index]
        i = j = 0
        while i < len(inner) or j < len(outer):
            inner_next = (
                inner_angles[i + 1]
                if i + 1 < len(inner_angles)
                else inner_angles[0] + 2.0 * math.pi
            )
            outer_next = (
                outer_angles[j + 1]
                if j + 1 < len(outer_angles)
                else outer_angles[0] + 2.0 * math.pi
            )
            if i < len(inner) and (j >= len(outer) or inner_next <= outer_next):
                faces.append((inner[i], outer[j % len(outer)], inner[(i + 1) % len(inner)]))
                i += 1
            else:
                faces.append((inner[i % len(inner)], outer[j], outer[(j + 1) % len(outer)]))
                j += 1

    edge_faces = {}
    for face_index, face in enumerate(faces):
        for edge_index in range(3):
            a = face[edge_index]
            b = face[(edge_index + 1) % 3]
            key = (min(a, b), max(a, b))
            edge_faces.setdefault(key, []).append(face_index)
    if any(len(adjacent) > 2 for adjacent in edge_faces.values()):
        raise RuntimeError("The generated triangulation contains a non-manifold edge.")

    mesh = rg.Mesh()
    for point in points:
        mesh.Vertices.Add(point)
    for face in faces:
        mesh.Faces.AddFace(*face)
    mesh.Normals.ComputeNormals()
    mesh.Compact()

    stretch_lines = []
    stretch_rest_lengths = []
    hinge_starts = []
    hinge_ends = []
    hinge_tips1 = []
    hinge_tips2 = []
    for edge, adjacent_faces in edge_faces.items():
        a, b = edge
        stretch_lines.append(rg.Line(points[a], points[b]))
        if a == 0 or b == 0:
            rest_length = initial_radius
        else:
            row_a = vertex_ring_index[a]
            row_b = vertex_ring_index[b]
            if row_a == row_b:
                rest_length = stitch_width
            else:
                angle_a = math.atan2(points[a].Y - origin.Y, points[a].X - origin.X)
                angle_b = math.atan2(points[b].Y - origin.Y, points[b].X - origin.X)
                angle_delta = abs(angle_a - angle_b)
                angle_delta = min(angle_delta, 2.0 * math.pi - angle_delta)
                mean_radius = 0.5 * (
                    math.hypot(points[a].X - origin.X, points[a].Y - origin.Y)
                    + math.hypot(points[b].X - origin.X, points[b].Y - origin.Y)
                )
                circumferential_part = min(stitch_width, angle_delta * mean_radius)
                rest_length = math.hypot(row_spacing, circumferential_part)
        stretch_rest_lengths.append(rest_length)

        if len(adjacent_faces) == 2:
            face1 = faces[adjacent_faces[0]]
            face2 = faces[adjacent_faces[1]]
            tip1 = next(index for index in face1 if index != a and index != b)
            tip2 = next(index for index in face2 if index != a and index != b)
            hinge_starts.append(points[a])
            hinge_ends.append(points[b])
            hinge_tips1.append(points[tip1])
            hinge_tips2.append(points[tip2])

    row_curves = []
    for row in vertex_rows[1:]:
        row_points = [points[index] for index in row]
        row_curves.append(rg.PolylineCurve(row_points + [row_points[0]]))

    boundary_edges = [edge for edge, adjacent in edge_faces.items() if len(adjacent) == 1]
    boundary_adjacency = {}
    for a, b in boundary_edges:
        boundary_adjacency.setdefault(a, set()).add(b)
        boundary_adjacency.setdefault(b, set()).add(a)
    remaining = set(boundary_adjacency)
    boundary_loops = 0
    while remaining:
        boundary_loops += 1
        pending = [remaining.pop()]
        while pending:
            current = pending.pop()
            for neighbour in boundary_adjacency[current]:
                if neighbour in remaining:
                    remaining.remove(neighbour)
                    pending.append(neighbour)

    parents = list(range(len(points)))

    def find_root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for face in faces:
        root = find_root(face[0])
        for index in face[1:]:
            other_root = find_root(index)
            if root != other_root:
                parents[other_root] = root
    connected_components = len(set(find_root(i) for i in range(len(points))))
    mesh_valid = mesh.IsValid
    if not mesh_valid or connected_components != 1 or boundary_loops != 1:
        raise RuntimeError(
            "Generated mesh validation failed: valid={}, components={}, boundary loops={}.".format(
                mesh_valid, connected_components, boundary_loops
            )
        )

    outer_boundary_points = [points[index] for index in vertex_rows[-1]]
    flat_outer_radius = initial_radius + (len(row_counts) - 1) * row_spacing
    report = (
        "Growth mesh | row counts: {} | vertices: {} | triangles: {} | "
        "valid: {} | components: {} | naked boundary edges: {} in {} loop(s) | "
        "vertex/edge-face intersection test: not performed{}".format(
            row_counts,
            len(points),
            len(faces),
            mesh_valid,
            connected_components,
            len(boundary_edges),
            boundary_loops,
            " | max_vertices reached" if limit_reached else "",
        )
    )
    return (
        mesh,
        stretch_lines,
        stretch_rest_lengths,
        hinge_starts,
        hinge_ends,
        hinge_tips1,
        hinge_tips2,
        row_curves,
        row_counts,
        points[0],
        outer_boundary_points,
        flat_outer_radius,
        report,
    )


def subdivide_crochet_display_mesh(mesh, levels=1):
    """Return a Loop-subdivided display copy without changing the solved mesh.

    Levels are limited to 0-2 to keep Grasshopper previews manageable. This
    refinement changes the displayed geometry only; never feed it back into
    the growth builder or Kangaroo goals.
    """
    levels = int(levels)
    if levels < 0 or levels > 2:
        raise ValueError("Display subdivision levels must be between 0 and 2.")
    if mesh is None:
        raise ValueError("mesh is required.")
    if levels == 0:
        return mesh

    points = [
        (vertex.X, vertex.Y, vertex.Z)
        for vertex in mesh.Vertices
    ]
    faces = []
    for face in mesh.Faces:
        if face.IsTriangle:
            faces.append((face.A, face.B, face.C))
        else:
            faces.append((face.A, face.B, face.C))
            faces.append((face.A, face.C, face.D))

    for _ in range(levels):
        edge_faces = {}
        neighbours = [set() for _ in points]
        for face in faces:
            for corner in range(3):
                a = face[corner]
                b = face[(corner + 1) % 3]
                opposite = face[(corner + 2) % 3]
                key = (min(a, b), max(a, b))
                edge_faces.setdefault(key, []).append(opposite)
                neighbours[a].add(b)
                neighbours[b].add(a)

        boundary_neighbours = [set() for _ in points]
        for edge, opposites in edge_faces.items():
            if len(opposites) == 1:
                a, b = edge
                boundary_neighbours[a].add(b)
                boundary_neighbours[b].add(a)

        smoothed_points = []
        for index, point in enumerate(points):
            boundary = boundary_neighbours[index]
            if len(boundary) == 2:
                first, second = (points[i] for i in boundary)
                smoothed_points.append(tuple(
                    0.75 * point[axis] + 0.125 * (first[axis] + second[axis])
                    for axis in range(3)
                ))
            else:
                adjacent = neighbours[index]
                valence = len(adjacent)
                if valence < 3:
                    smoothed_points.append(point)
                    continue
                beta = 3.0 / 16.0 if valence == 3 else 3.0 / (8.0 * valence)
                smoothed_points.append(tuple(
                    (1.0 - valence * beta) * point[axis]
                    + beta * sum(points[i][axis] for i in adjacent)
                    for axis in range(3)
                ))

        edge_indices = {}
        for edge, opposites in edge_faces.items():
            a, b = edge
            if len(opposites) == 2:
                c, d = opposites
                point = tuple(
                    0.375 * (points[a][axis] + points[b][axis])
                    + 0.125 * (points[c][axis] + points[d][axis])
                    for axis in range(3)
                )
            else:
                point = tuple(
                    0.5 * (points[a][axis] + points[b][axis])
                    for axis in range(3)
                )
            edge_indices[edge] = len(smoothed_points)
            smoothed_points.append(point)

        refined_faces = []
        for a, b, c in faces:
            ab = edge_indices[(min(a, b), max(a, b))]
            bc = edge_indices[(min(b, c), max(b, c))]
            ca = edge_indices[(min(c, a), max(c, a))]
            refined_faces.extend((
                (a, ab, ca),
                (b, bc, ab),
                (c, ca, bc),
                (ab, bc, ca),
            ))
        points = smoothed_points
        faces = refined_faces

    refined_mesh = rg.Mesh()
    for x, y, z in points:
        refined_mesh.Vertices.Add(rg.Point3d(x, y, z))
    for a, b, c in faces:
        refined_mesh.Faces.AddFace(a, b, c)
    refined_mesh.Normals.ComputeNormals()
    refined_mesh.Compact()
    if not refined_mesh.IsValid:
        raise RuntimeError("Display subdivision produced an invalid mesh.")
    return refined_mesh

"""Create a full hyperbolic crochet-style surface mesh."""

import math
import Rhino.Geometry as rg


def create_hyperbolic_surface(
    backbone,
    rows=24,
    row_spacing=1.0,
    initial_stitches=16,
    growth_factor=1.1,
    ruffle_size=1.0,
    ruffle_spacing=12.0,
    curl_radius=2.0,
    curl_turns=2.0,
    samples=240,
):
    """Create a growing, ruffled sheet that curls around its guide curve.

    backbone       : Rhino.Geometry.Curve -- the initial row/path
    rows           : int -- number of growth rows beyond the initial row
    row_spacing    : float -- distance between successive rows
    initial_stitches: int -- stitch count in the initial row
    growth_factor  : float -- stitch-count multiplier per row (minimum 1)
    ruffle_size    : float -- scale of growth-driven ruffle height
    ruffle_spacing : float -- distance between wave peaks along each row
    curl_radius    : float -- distance the sheet winds around the guide curve
    curl_turns     : float -- rotations along the length of the guide curve
    samples        : int -- mesh samples along the backbone (minimum 3)

    Each row's stitch count grows by growth_factor. The added material is
    represented by waves whose height approaches ruffle_size. Successive rows
    form a surface around a curl path whose axis follows the guide curve.
    """
    if not isinstance(backbone, rg.Curve):
        raise TypeError("backbone must be a Rhino.Geometry.Curve.")

    for name, value in (
        ("row_spacing", row_spacing),
        ("growth_factor", growth_factor),
        ("ruffle_size", ruffle_size),
        ("ruffle_spacing", ruffle_spacing),
        ("curl_radius", curl_radius),
        ("curl_turns", curl_turns),
    ):
        if not math.isfinite(value):
            raise ValueError("{} must be a finite number.".format(name))

    if row_spacing <= 0:
        raise ValueError("row_spacing must be greater than 0.")
    if growth_factor < 1:
        raise ValueError("growth_factor must be at least 1.")
    if ruffle_size < 0:
        raise ValueError("ruffle_size must be 0 or greater.")
    if ruffle_spacing <= 0:
        raise ValueError("ruffle_spacing must be greater than 0.")

    row_count = int(rows)
    stitch_count = int(initial_stitches)
    sample_count = int(samples)
    if row_count < 1:
        raise ValueError("rows must be at least 1.")
    if stitch_count < 2:
        raise ValueError("initial_stitches must be at least 2.")
    if sample_count < 3:
        raise ValueError("samples must be at least 3.")

    curve_length = backbone.GetLength()
    if curve_length <= 0:
        raise ValueError("backbone must have a non-zero length.")

    sample_count = max(
        sample_count,
        int(math.ceil(curve_length / ruffle_spacing * 8.0)) + 1,
        int(math.ceil(abs(curl_turns) * 16.0)) + 1,
    )
    parameters = backbone.DivideByCount(sample_count - 1, True)
    if parameters is None or len(parameters) != sample_count:
        raise ValueError("Could not divide backbone into the requested samples.")

    world_z = rg.Vector3d.ZAxis
    world_x = rg.Vector3d.XAxis
    frames = []
    previous_lateral = None
    distances = [
        curve_length * index / float(sample_count - 1)
        for index in range(sample_count)
    ]

    for parameter in parameters:
        point = backbone.PointAt(parameter)
        tangent = backbone.TangentAt(parameter)
        if not tangent.Unitize():
            raise ValueError("backbone has a zero-length tangent.")

        if previous_lateral is None:
            lateral = rg.Vector3d.CrossProduct(world_z, tangent)
            if lateral.Length < 1e-8:
                lateral = rg.Vector3d.CrossProduct(world_x, tangent)
        else:
            lateral = previous_lateral - tangent * (previous_lateral * tangent)
            if lateral.Length < 1e-8:
                lateral = rg.Vector3d.CrossProduct(world_z, tangent)
                if lateral.Length < 1e-8:
                    lateral = rg.Vector3d.CrossProduct(world_x, tangent)

        if not lateral.Unitize():
            raise ValueError("Could not orient the ribbon along backbone.")

        normal = rg.Vector3d.CrossProduct(tangent, lateral)
        if not normal.Unitize():
            raise ValueError("Could not calculate the ribbon's surface normal.")

        frames.append((point, lateral, normal))
        previous_lateral = lateral

    curl_points = []
    for index, frame in enumerate(frames):
        point, lateral, normal = frame
        angle = 2.0 * math.pi * curl_turns * distances[index] / curve_length
        radial = lateral * math.cos(angle) + normal * math.sin(angle)
        curl_points.append(point + radial * curl_radius)

    curl_frames = []
    previous_lateral = None
    for index, point in enumerate(curl_points):
        if index == 0:
            tangent = curl_points[1] - curl_points[0]
            seed_lateral = frames[index][1]
        elif index == sample_count - 1:
            tangent = curl_points[index] - curl_points[index - 1]
            seed_lateral = previous_lateral
        else:
            tangent = curl_points[index + 1] - curl_points[index - 1]
            seed_lateral = previous_lateral

        if not tangent.Unitize():
            raise ValueError("Could not calculate the curl path tangent.")

        if seed_lateral is None:
            seed_lateral = rg.Vector3d.CrossProduct(world_z, tangent)
            if seed_lateral.Length < 1e-8:
                seed_lateral = rg.Vector3d.CrossProduct(world_x, tangent)
        lateral = seed_lateral - tangent * (seed_lateral * tangent)
        if lateral.Length < 1e-8:
            lateral = rg.Vector3d.CrossProduct(world_z, tangent)
            if lateral.Length < 1e-8:
                lateral = rg.Vector3d.CrossProduct(world_x, tangent)
        if not lateral.Unitize():
            raise ValueError("Could not orient the ribbon along its curl path.")

        normal = rg.Vector3d.CrossProduct(tangent, lateral)
        if not normal.Unitize():
            raise ValueError("Could not calculate the curl surface normal.")
        curl_frames.append((point, lateral, normal))
        previous_lateral = lateral

    mesh = rg.Mesh()
    row_vertex_count = sample_count
    mesh_row_count = row_count * 4
    for mesh_row_index in range(mesh_row_count + 1):
        row_position = row_count * mesh_row_index / float(mesh_row_count)
        row_stitches = int(math.ceil(
            stitch_count * growth_factor ** row_position
        ))
        excess_ratio = max(
            0.0, (row_stitches - stitch_count) / float(stitch_count)
        )
        amplitude = ruffle_size * math.sqrt(
            excess_ratio / (1.0 + excess_ratio)
        )

        for along_index, frame in enumerate(curl_frames):
            point, lateral, normal = frame
            wave_offset = amplitude * math.sin(
                2.0 * math.pi * distances[along_index] / ruffle_spacing
            )
            row_offset = lateral * (row_position * row_spacing)
            mesh.Vertices.Add(point + row_offset + normal * wave_offset)

    for row_index in range(mesh_row_count):
        row_start = row_index * row_vertex_count
        next_row_start = row_start + row_vertex_count
        for along_index in range(sample_count - 1):
            a0 = row_start + along_index
            b0 = a0 + 1
            c0 = next_row_start + along_index + 1
            d0 = next_row_start + along_index
            mesh.Faces.AddFace(a0, b0, c0, d0)

    mesh.Normals.ComputeNormals()
    mesh.Compact()
    return mesh


def create_rotating_crochet_surface(
    base_axis,
    turns=4.0,
    radius=1.0,
    band_width=2.2,
    ruffle_size=0.2,
    ruffle_spacing=1.1,
    end_taper=0.18,
    taper_power=0.65,
    start_angle=0.0,
    axis_samples=180,
    width_samples=56,
):
    """Create a tapered, twisted ribbon around a Rhino axis curve.

    The axis curve sets the centreline. ``turns`` rotates the band around its
    local frame from one end to the other. ``band_width`` is its approximate
    arc width at the middle; ``ruffle_size`` and ``ruffle_spacing`` add smaller
    radial folds across that width. The ends taper toward the axis without
    collapsing mesh vertices to a degenerate point.
    """
    if not isinstance(base_axis, rg.Curve):
        raise TypeError("base_axis must be a Rhino.Geometry.Curve.")

    for name, value in (
        ("turns", turns),
        ("radius", radius),
        ("band_width", band_width),
        ("ruffle_size", ruffle_size),
        ("ruffle_spacing", ruffle_spacing),
        ("end_taper", end_taper),
        ("taper_power", taper_power),
        ("start_angle", start_angle),
    ):
        if not math.isfinite(value):
            raise ValueError("{} must be a finite number.".format(name))

    if radius <= 0.0:
        raise ValueError("radius must be greater than 0.")
    if band_width <= 0.0:
        raise ValueError("band_width must be greater than 0.")
    if ruffle_size < 0.0 or ruffle_size >= radius:
        raise ValueError("ruffle_size must be non-negative and smaller than radius.")
    if ruffle_spacing <= 0.0:
        raise ValueError("ruffle_spacing must be greater than 0.")
    if not 0.0 <= end_taper <= 0.45:
        raise ValueError("end_taper must be between 0 and 0.45.")
    if taper_power <= 0.0:
        raise ValueError("taper_power must be greater than 0.")

    axis_samples = int(axis_samples)
    width_samples = int(width_samples)
    if axis_samples < 8:
        raise ValueError("axis_samples must be at least 8.")
    if width_samples < 8:
        raise ValueError("width_samples must be at least 8.")

    axis_length = base_axis.GetLength()
    if axis_length <= 1e-8:
        raise ValueError("base_axis must have a non-zero length.")
    parameters = base_axis.DivideByCount(axis_samples - 1, True)
    if parameters is None or len(parameters) != axis_samples:
        raise ValueError("Could not divide base_axis into the requested samples.")

    world_z = rg.Vector3d.ZAxis
    world_x = rg.Vector3d.XAxis
    frames = []
    previous_lateral = None
    for index, parameter in enumerate(parameters):
        point = base_axis.PointAt(parameter)
        tangent = base_axis.TangentAt(parameter)
        if not tangent.Unitize():
            raise ValueError("base_axis has a zero-length tangent.")

        if previous_lateral is None:
            lateral = rg.Vector3d.CrossProduct(world_z, tangent)
            if lateral.Length < 1e-8:
                lateral = rg.Vector3d.CrossProduct(world_x, tangent)
        else:
            lateral = previous_lateral - tangent * (previous_lateral * tangent)
            if lateral.Length < 1e-8:
                lateral = rg.Vector3d.CrossProduct(world_z, tangent)
                if lateral.Length < 1e-8:
                    lateral = rg.Vector3d.CrossProduct(world_x, tangent)

        if not lateral.Unitize():
            raise ValueError("Could not orient a frame along base_axis.")
        normal = rg.Vector3d.CrossProduct(tangent, lateral)
        if not normal.Unitize():
            raise ValueError("Could not calculate the frame normal.")
        frames.append((point, lateral, normal, index / float(axis_samples - 1)))
        previous_lateral = lateral

    mesh = rg.Mesh()
    minimum_end_scale = 0.035
    for point, lateral, normal, position in frames:
        if end_taper == 0.0:
            envelope = 1.0
        else:
            taper_fraction = min(
                1.0,
                position / end_taper,
                (1.0 - position) / end_taper,
            )
            envelope = max(
                minimum_end_scale,
                taper_fraction ** taper_power,
            )

        angle = math.radians(start_angle) + 2.0 * math.pi * turns * position
        for width_index in range(width_samples):
            across = width_index / float(width_samples - 1) - 0.5
            arc_position = (across + 0.5) * band_width * envelope
            wave = math.sin(2.0 * math.pi * arc_position / ruffle_spacing)
            local_radius = envelope * (radius + ruffle_size * wave)
            local_angle = angle + across * band_width / radius
            radial = lateral * math.cos(local_angle) + normal * math.sin(local_angle)
            mesh.Vertices.Add(point + radial * local_radius)

    for axis_index in range(axis_samples - 1):
        row_start = axis_index * width_samples
        next_row_start = row_start + width_samples
        for width_index in range(width_samples - 1):
            a = row_start + width_index
            b = a + 1
            c = next_row_start + width_index + 1
            d = next_row_start + width_index
            mesh.Faces.AddFace(a, b, c, d)

    mesh.Normals.ComputeNormals()
    mesh.Compact()
    return mesh

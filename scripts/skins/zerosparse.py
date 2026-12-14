"""Zero Sparse skin for the endurance car: the ZS mark and word mark, the web address and the tag line,
on a navy livery with the Night palette's blue accent (the game side is in src/car/specs.ts, SKINS).

Placement (game space: x = the car's left, y = up, z = forward) keeps clear of the door and hood numbers
the game adds. Artwork: scripts/skins/zerosparse/*.png, drawn by dev/skin-art.html.
"""
ID = 'zerosparse'
CAR = 'endurance'

DECALS = [
    # word mark on the rear deck between the pods, readable from behind (the chase camera)
    dict(image='wordmark.png', center=(0, 0.78, -1.55), direction=(0, -1, 0), right=(-1, 0, 0), width=1.05, height=0.165),
    # web address along each rear pod's shoulder, reading front to back from that side
    dict(image='url.png', center=(0.86, 0.84, -1.30), direction=(-0.35, -1, 0), right=(0, 0, -1), width=1.10, height=0.12),
    dict(image='url.png', center=(-0.86, 0.84, -1.30), direction=(0.35, -1, 0), right=(0, 0, 1), width=1.10, height=0.12),
    # the mark on the flat outer face of each front pod's top (inboard of it the pod drops away steeply)
    dict(image='mark.png', center=(0.83, 0.81, 1.40), direction=(-0.37, -0.93, 0), right=(0, 0, -1), width=0.19, height=0.19),
    dict(image='mark.png', center=(-0.83, 0.81, 1.40), direction=(0.37, -0.93, 0), right=(0, 0, 1), width=0.19, height=0.19),
    # tag line across the nose, readable from in front
    dict(image='tag.png', center=(0, 0.42, 1.98), direction=(0, -1, -0.3), right=(1, 0, 0), width=0.62, height=0.078),
]

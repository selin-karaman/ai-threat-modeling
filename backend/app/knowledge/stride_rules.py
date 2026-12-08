from app.schemas import ComponentType, Stride, SystemModel

S, T, R, I, D, E = (
    Stride.SPOOFING,
    Stride.TAMPERING,
    Stride.REPUDIATION,
    Stride.INFORMATION_DISCLOSURE,
    Stride.DENIAL_OF_SERVICE,
    Stride.ELEVATION_OF_PRIVILEGE,
)

STRIDE_RULES: dict[ComponentType, tuple[Stride, ...]] = {
    ComponentType.ACTOR: (S, R),
    ComponentType.EXTERNAL_SERVICE: (S, R, I),
    ComponentType.FRONTEND: (S, T, I, E),
    ComponentType.API: (S, T, R, I, D, E),
    ComponentType.SERVICE: (S, T, R, I, D, E),
    ComponentType.AUTH_PROVIDER: (S, T, R, I, D, E),
    ComponentType.DATABASE: (T, R, I, D),
    ComponentType.FILE_STORAGE: (T, R, I, D),
    ComponentType.MESSAGE_QUEUE: (T, I, D),
}


def expected_pairs(system: SystemModel) -> list[tuple[str, Stride]]:
    return [(c.id, category) for c in system.components for category in STRIDE_RULES[c.type]]

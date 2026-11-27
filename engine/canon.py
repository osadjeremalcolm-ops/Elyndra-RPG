"""Versioned candidate canon; rank identifiers are not advancement gates."""
from types import MappingProxyType

_RAW = {
    "arcane": (0, "Spark;Initiate;Apprentice;Adept;Magister;High Magister;Grand Magister;Archmage;Grand Archmage;Sage;Mythic Magus;Transcendent;Absolute"),
    "martial": (0, "Common;Trained;Veteran;Elite;Adept;Master;Grandmaster;Saint;War Saint;Martial Legend;Transcendent"),
    "soul": (1, "Soul Sensitivity;Soul Perception;Inner Awareness;Soul Anchoring;Soul Condensation;Soul Projection;Soul Manifestation;Astral Formation;Astral Embodiment;Sovereign Presence;Soul Territory;Soul Dominion;Eternal Anchor;Deathless Identity"),
    "covenant": (1, "Spirit Listener;Spirit Speaker;Covenant Initiate;Resonant Partner;Spirit Conduit;Manifestation Adept;Covenant Embodiment;Harmonic Confluence;Greater Conduit;Covenant Nexus;Sovereign Communion;Transcendent Accord"),
    "bloodline": (0, "Latent;Initial Awakening;Blood Activation;Physiological Integration;Lesser Expression;Blood Refinement;Greater Expression;Ancestral Resonance;Blood Metamorphosis;Perfected Integration;Ancestral Realisation;Lineage Transcendence;Progenitor Divergence"),
    "runic": (1, "Rune Apprentice;Inscriber;Advanced Inscriber;Circuitwright;Advanced Circuitwright;Arraywright;Matrixwright;Matrix Architect;Core Architect;Greater Architect;Grand Architect;Dominion Architect;Spatial Architect;Realm Architect;World Architect"),
    "invocation": (1, "Sacred Awareness;Sacred Resonance;Recognition;Investiture;Invocation;Consecration;Greater Invocation;Intercession;Sacred Manifestation;Sanctification;Divine Conduit;Exalted Authority;Divine Eminence"),
    "realm": (1, "Realm Sensitivity;Law Perception;Environmental Resonance;Acclimation;Law Adaptation;Realm Imprinting;Lesser Conduction;Greater Conduction;Law Manifestation;Realm Anchoring;Boundary Formation;Boundary Weaving;Realm Embodiment;Living Realm Nexus"),
    "ascension": (0, "Divine Spark;Lesser Divinity;Nascent God;Minor God;Established God;True God;Greater God;High God;Divine Sovereign;Celestial Sovereign;Supreme Deity;Primordial Sovereign;Origin Deity"),
}
CANON_VERSION = 2
RANKS = MappingProxyType({
    discipline: MappingProxyType(dict(enumerate(names.split(";"), start)))
    for discipline, (start, names) in _RAW.items()
})
DEFINITIONS = frozenset({
    "actor.divine", "soul.identity", "authority.divine", "bond.patron",
    "shrine.divine", "domain.divine", "ledger.divinity", "lineage.divine",
    "manifestation.divine", "physiology.meridian", "resource.dp",
    "resource.fixture_energy", "action.fixture_effort",
})

class SchemaError(ValueError):
    pass

def rank_name(discipline, rank):
    if type(discipline) is not str or type(rank) is not int:
        raise SchemaError("invalid rank reference")
    try:
        return RANKS[discipline][rank]
    except KeyError as exc:
        raise SchemaError("unknown rank reference") from exc

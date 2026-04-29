"""Three predefined story seeds for evaluation."""
from models import StorySeed


SEEDS = [
    StorySeed(
        id="linear-lighthouse",
        label="The Lighthouse Keeper",
        category="linear",
        text=(
            "An aging lighthouse keeper on a remote North Atlantic island spots a "
            "stranded sailor during a violent storm. Over a single night, he rows "
            "through impossible waves to save the man, only to discover at dawn that "
            "the boat he saw was a vessel from his own past — the night his brother "
            "vanished forty years ago. Tell this in a clear, linear arc with hope "
            "rising at the very end."
        ),
    ),
    StorySeed(
        id="ambiguous-clocktower",
        label="The Clock That Forgot",
        category="ambiguous",
        text=(
            "A clock. A girl who is older than the clock. A city that pretends "
            "neither exist. Something happens at 3:17, and again at 3:17. Use what "
            "you can imagine."
        ),
    ),
    StorySeed(
        id="dialogue-scifi-mars",
        label="Last Transmission from Mars",
        category="dialogue-heavy",
        text=(
            "Two astronauts, KIRA (37, mission commander, pragmatic) and DESH (29, "
            "engineer, idealist), sit in the failing comms bay of a Mars habitat as "
            "the oxygen alarms count down. Earth is 14 minutes away by radio. They "
            "argue about whether to send the truth or a comforting lie. The story "
            "should be heavy on rapid-fire dialogue, with strong character voice and "
            "a sci-fi noir mood. Sub-plots: an unsent letter, a child's drawing, a "
            "broken promise."
        ),
    ),
]


def get_seed(seed_id: str) -> StorySeed | None:
    for s in SEEDS:
        if s.id == seed_id:
            return s
    return None

"""Uma cena para cada momento do jogo."""

from worklife.flow import Step
from worklife.scenes.base import Scene
from worklife.scenes.ending import EndingScene
from worklife.scenes.facade import FacadeScene
from worklife.scenes.office import OfficeScene
from worklife.scenes.outcome import OutcomeScene
from worklife.scenes.splash import AcademyScene, StudioScene
from worklife.scenes.walk import WalkScene

SCENES: dict[Step, type[Scene]] = {
    Step.STUDIO: StudioScene,
    Step.ACADEMY: AcademyScene,
    Step.TITLE: FacadeScene,
    Step.FALL: FacadeScene,
    Step.PREMISE: OfficeScene,
    Step.BRIEFING: OfficeScene,
    Step.QUESTION: OfficeScene,
    Step.OUTCOME: OutcomeScene,
    Step.WALK: WalkScene,
    Step.LEAVE: WalkScene,
    Step.ENDING: EndingScene,
    Step.CREDITS: EndingScene,
}

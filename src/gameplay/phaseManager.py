import pygame
import src.core.settings as settings
import src.core.sceneManager as scenes

def decide(events):

    if settings.currentState == settings.States.INIT:
        scenes.showInitScene()

    elif settings.currentState == settings.States.INIT_TO_PROJECT:
        pass

    elif settings.currentState == settings.States.PROJECT:
        pass

    elif settings.currentState == settings.States.PROJECT_REACTION:
        pass

    elif settings.currentState == settings.States.PROJECT_TO_PRODUCT:
        pass

    elif settings.currentState == settings.States.PRODUCT:
        pass

    elif settings.currentState == settings.States.PRODUCT_REACTION:
        pass

    elif settings.currentState == settings.States.PRODUCT_TO_BUSINESS:
        pass

    elif settings.currentState == settings.States.BUSINESS:
        pass

    elif settings.currentState == settings.States.BUSINESS_REACTION:
        pass

    elif settings.currentState == settings.States.BUSINESS_TO_MARKETING:
        pass

    elif settings.currentState == settings.States.MARKETING:
        pass

    elif settings.currentState == settings.States.MARKETING_REACTION:
        pass

    elif settings.currentState == settings.States.MARKETING_TO_FINAL:
        pass

    elif settings.currentState == settings.States.FINAL:
        pass    
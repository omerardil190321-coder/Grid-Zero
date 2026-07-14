import pygame
import sys
from settings import *
from game import Game
from sounds import SoundManager


def main():
    pygame.init()

    # Mixer: stereo, 44100 Hz, 16-bit signed, 512 buffer (düşük gecikme)
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.mixer.init()

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    sounds = SoundManager()
    sounds.load()

    game = Game(screen, clock, sounds)
    game.run()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

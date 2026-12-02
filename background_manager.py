import pygame
from utils import resource_path



class BackgroundManager():

    def __init__(self, width, height, default_color, screen):

        self.width = width
        self.height = height
        self.default_color = default_color
        self.screen = screen

        self.background = None


    def load_static_background(self, game_map):

        if game_map.background:
            self.background = pygame.image.load(resource_path(f"assets/backgrounds/{game_map.background}")).convert()
        else:
            self.background = None

    def draw_static_background(self, screen):

        if self.background:
            screen.blit(self.background, (0,0))
        else:
            screen.fill(self.default_color)

    '''    
    def _draw_repeating_parallax(self, image, speed, y):
            parallax_x = -self.camera.x * speed
            cycle_width = image.width
            scroll_distance = -parallax_x
            current_offset = scroll_distance % cycle_width
            draw_x = -current_offset
            while draw_x < self.WIDTH:
                self.screen.blit(image, (draw_x, y))
                draw_x += image.width
    '''


            



import pygame
from utils import resource_path



class BackgroundManager():

    def __init__(self, width, height, default_color):

        self.width = width
        self.height = height
        self.default_color = default_color
        
        self.background = None
        self.parallax_layers = []
        self.parallax_01 = None
        self.parallax_02 = None
        self.parallax_03 = None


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

    
    def draw_repeating_parallax(self, screen, camera, image, speed, y):
            parallax_x = -camera.x * speed
            cycle_width = image.width
            scroll_distance = -parallax_x
            current_offset = scroll_distance % cycle_width
            draw_x = -current_offset
            while draw_x < self.width:
                screen.blit(image, (draw_x, y))
                draw_x += image.width

    '''
    def load_parallax_images(self, game_map):
        if game_map.parallax_01:
            self.parallax_01 = pygame.image.load( resource_path(f"assets/backgrounds/{game_map.parallax_01}") ).convert_alpha()
        else:
            self.parallax_01 = None
        if game_map.parallax_02:
            self.parallax_02 = pygame.image.load( resource_path(f"assets/backgrounds/{game_map.parallax_02}") ).convert_alpha()
        else:
            self.parallax_02 = None
        if game_map.parallax_03:
            self.parallax_03 = pygame.image.load( resource_path(f"assets/backgrounds/{game_map.parallax_03}") ).convert_alpha()
        else:
            self.parallax_03 = None
    '''

    def load_parallax_images(self, game_map):

        self.parallax_layers = [] #this is here to reset the list at the start of each room
        
        #layer data contains the filenames and properties that we get from tiled
        #parallax_layers contain the actual pygame surfaces and variables that we use when we draw 
        
        layer_data = [
            (game_map.parallax_01, game_map.parallax_01_speed, game_map.parallax_01_y),
            (game_map.parallax_02, game_map.parallax_02_speed, game_map.parallax_02_y),
            (game_map.parallax_03, game_map.parallax_03_speed, game_map.parallax_03_y) ]

        #loop through the tuple and append payallax_layers list[]
        for filename, speed, y in layer_data:

            if filename:
                image = pygame.image.load( resource_path(f"assets/backgrounds/{filename}") ).convert_alpha()

                self.parallax_layers.append( (image, speed, y) )

    def draw_parallax(self, screen, camera):

        for image, speed, y in self.parallax_layers:

            self.draw_repeating_parallax( screen, camera, image, speed,y )
    


            



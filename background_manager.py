import pygame
from utils import resource_path



class BackgroundManager():

    def __init__(self, width, height, default_color):

        self.width = width
        self.height = height
        self.default_color = default_color
        
        self.background = None
        self.parallax_layers = []
        self.foreground_trees = []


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

    def load_foreground(self, room_name):

        self.foreground_trees = []

        if room_name == "parallax01.tmx" or room_name == "room_start.tmx":
            tree_groups = [ ("treegroup_A.png", 0),
                            ("treegroup_B.png", 268),
                            ("treegroup_C.png", 462),
                            ("treegroup_D.png", 732) ]
            loaded_tree_groups = []
            for filename, tree_x in tree_groups:
                tree_image = pygame.image.load(resource_path(f"assets/backgrounds/{filename}")).convert_alpha()
                tree_image = pygame.transform.scale_by(tree_image, 2.5)
                tree_y = self.height - tree_image.get_height() + 16
                loaded_tree_groups.append( (tree_image, tree_x, tree_y) )
            tree_repeat_width = 900
            for repeat in range(5): # this is cheating by making it in range(5) but ...  oh well - it works to repeat it across the room
                for tree_image, tree_x, tree_y in loaded_tree_groups: #python tuples used in loops like this are magic
                    repeated_x = tree_x + repeat * tree_repeat_width # repeat is 0 for the first loop and then +1 for each after
                    self.foreground_trees.append({ "image":tree_image, "x":repeated_x, "y":tree_y })



    def draw_parallax(self, screen, camera):

        for image, speed, y in self.parallax_layers:

            self.draw_repeating_parallax( screen, camera, image, speed,y )

    def draw_foreground(self, screen, camera):
        for tree in self.foreground_trees:
            tree_screen_x = tree["x"] - camera.x * 0.8
            screen.blit(tree["image"], (tree_screen_x, tree["y"]))
    


            



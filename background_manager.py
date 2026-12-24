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
        self.clouds = []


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

        if room_name == "parallax01.tmx" or room_name == "room_start.tmx" or room_name == "parallax01easier.tmx":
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

    def load_clouds(self, room_name):

        self.clouds = []

        if room_name == "room_start.tmx":
            cloud_image_B = pygame.image.load(resource_path("assets/backgrounds/cloud_B.png")).convert_alpha()
            cloud_image_B = pygame.transform.scale_by(cloud_image_B, 2.0)
            self.clouds.append({"image":cloud_image_B, "x": 480.0, "y": 150, "parallax": 0.08, "drift_speed": 0.10})
            
            cloud_image_D = pygame.image.load(resource_path("assets/backgrounds/cloud_D.png")).convert_alpha()
            cloud_image_D = pygame.transform.scale_by(cloud_image_D, 2.1)
            self.clouds.append({"image":cloud_image_D, "x": 100.0, "y": 350, "parallax": 0.07, "drift_speed": 0.07})
            
            cloud_image_E = pygame.image.load(resource_path("assets/backgrounds/cloud_E.png")).convert_alpha()
            cloud_image_E = pygame.transform.scale_by(cloud_image_E, 2.2)
            self.clouds.append({"image":cloud_image_E, "x": 800.0, "y": 270, "parallax": 0.10, "drift_speed": 0.08})
        
        elif room_name == "parallax01.tmx":
            cloud_image_A = pygame.image.load(resource_path("assets/backgrounds/cloud_A.png")).convert_alpha()
            cloud_image_A = pygame.transform.scale_by(cloud_image_A, 1.8)
            self.clouds.append({"image":cloud_image_A, "x":0.0, "y":0, "parallax": 0.12, "drift_speed": 0.09})

            cloud_image_B = pygame.image.load(resource_path("assets/backgrounds/cloud_B.png")).convert_alpha()
            cloud_image_B = pygame.transform.scale_by(cloud_image_B, 2.0)
            self.clouds.append({"image":cloud_image_B, "x": 580.0, "y": 130, "parallax": 0.08, "drift_speed": 0.08})
        
            cloud_image_C = pygame.image.load(resource_path("assets/backgrounds/cloud_C.png")).convert_alpha()
            cloud_image_C = pygame.transform.scale_by(cloud_image_C, 2.0)
            self.clouds.append({"image":cloud_image_C, "x": 1100.0, "y": 220, "parallax": 0.10, "drift_speed": 0.10})

            cloud_image_D = pygame.image.load(resource_path("assets/backgrounds/cloud_D.png")).convert_alpha()
            cloud_image_D = pygame.transform.scale_by(cloud_image_D, 2.1)
            self.clouds.append({"image":cloud_image_D, "x": 1050.0, "y": 290, "parallax": 0.09, "drift_speed": 0.12})

            cloud_image_E = pygame.image.load(resource_path("assets/backgrounds/cloud_E.png")).convert_alpha()
            cloud_image_E = pygame.transform.scale_by(cloud_image_E, 2.2)
            self.clouds.append({"image":cloud_image_E, "x": 1400.0, "y": 270, "parallax": 0.10, "drift_speed": 0.12})

    def load_tiled_clouds(self, game_map):
        # append clouds from Tiled without changing old room-specific clouds
        for cloud in game_map.clouds:
            self.clouds.append({
                "image": cloud["image"],
                "x": cloud["x"],
                "y": cloud["y"],
                "parallax": cloud["parallax"],
                "drift_speed": cloud["drift_speed"], })

    def update_clouds(self):
        for cloud in self.clouds:
            cloud["x"] -= cloud["drift_speed"]

    def draw_clouds(self, screen, camera):
        for cloud in self.clouds:
            cloud_screen_x = cloud["x"] - camera.x * cloud["parallax"]
            screen.blit( cloud["image"], (round(cloud_screen_x), cloud["y"]) )

    def draw_parallax(self, screen, camera):

        for image, speed, y in self.parallax_layers:
            self.draw_repeating_parallax( screen, camera, image, speed,y )

    def draw_foreground(self, screen, camera):
        for tree in self.foreground_trees:
            tree_screen_x = tree["x"] - camera.x * 0.8
            screen.blit( tree["image"], (tree_screen_x, tree["y"]) )
    


            



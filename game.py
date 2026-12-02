import pygame
from player import Player
from map_loader import MapLoader
from input_manager import InputManager
from audio_manager import AudioManager
from blood_particle import BloodParticle
from objects import *
from animation import ScrollingText
from camera import Camera
from utils import resource_path, rect_hits_polygon
from background_manager import BackgroundManager

class Game:

    WIDTH = 800
    HEIGHT = 608
    FPS = 50
    DEFAULT_BACKGROUND_COLOR = (135, 206, 235)
    TITLE = "I Wanna Return 0"
    
    def __init__(self):
        
        pygame.init()

        self.window = pygame.display.set_mode((self.WIDTH, self.HEIGHT), pygame.RESIZABLE)
        self.screen = pygame.Surface((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption(self.TITLE)
        self.clock = pygame.time.Clock()

        self.debug_mode = False
        self.debug_font = pygame.font.Font(None, 32)
        
        # Input
        self.input = InputManager()
        
        # Sound effects
        self.audio = AudioManager()

        # Death particle effect
        self.blood_particles = []

        # Player
        self.respawn_x = 96
        self.respawn_y = 96
        self.player = Player(self.respawn_x, self.respawn_y, self.audio)
        self.player_dead = False

        # Game over
        self.game_over_font = pygame.font.Font(None, 96)
        self.restart_font = pygame.font.Font(None, 35)

        # Reusable object assets
        # Coin collectable
        self.coin_sheet = pygame.image.load(resource_path("assets/coin_gold.png")).convert_alpha()
        # Warps
        self.warp_image = pygame.image.load(resource_path("assets/Warp.png")).convert_alpha()
        # Saves
        self.save_image = pygame.image.load(resource_path("assets/Save_0.png")).convert_alpha()
        self.save_active_image = pygame.image.load(resource_path("assets/Save_1.png")).convert_alpha()
        # Moving platforms
        self.moving_platform_image = pygame.image.load(resource_path("assets/MovingPlatform.png")).convert_alpha()

        # Note: these live here for the reason specifically for MOVING_spikes from actionTRIGGER
        # our static spikes live in our tiled data
        self.spike_images = {  "up": pygame.image.load(resource_path("assets/SpikeUp-metal.png")).convert_alpha(),
                             "down": pygame.image.load(resource_path("assets/SpikeDown-metal.png")).convert_alpha(),
                             "left": pygame.image.load(resource_path("assets/SpikeLeft-metal.png")).convert_alpha(),
                            "right": pygame.image.load(resource_path("assets/SpikeRight-metal.png")).convert_alpha() }
        
        # Room state
        self.game_map = None
        self.current_room = None

        # Tiled data / background and parallax data
        self.background = None
        self.parallax_01 = None
        self.parallax_02 = None
        self.parallax_03 = None
        self.foreground_trees = []
        self.clouds = []

        self.background_manager = BackgroundManager(self.WIDTH, self.HEIGHT, self.DEFAULT_BACKGROUND_COLOR, self.screen)

        # Dynamic room objects
        self.coins = []
        self.warps = []
        self.saves = []
        self.moving_spikes = []
        self.triggers = []
        self.moving_platforms = []
        self.end_text = None
        self.end_font = pygame.font.Font(None, 36)

        # Initialize a camera
        self.camera = Camera(self.WIDTH, self.HEIGHT)

        # Load starting room 
        self.load_room("room_start.tmx")

        self.second_timer = 0 # for the once per second update checks
        self.deaths = 0
        self.elapsed_seconds = 0
        self.stats_display_mode = ""


        # RUNNING
        self.running = True
    
    # --------------
    # MAIN GAME LOOP
    # --------------
    def run(self):
        while self.running:
            self.clock.tick(self.FPS)

            # ------
            # Events
            # ------
            self.input.begin_frame()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

                #toggle debug mode
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F3:
                        self.debug_mode = not self.debug_mode
                        print("debug_mode: ", self.debug_mode)
                if (self.debug_mode and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
                    game_position = self._window_to_game_position(event.pos)
                    if game_position is not None:
                        game_x, game_y = game_position
                        world_x = game_x + self.camera.x - 16
                        world_y = game_y + self.camera.y - 16
                        #print(event.pos)
                        self.player.teleport(world_x, world_y)
                        #self explanatory - we make our respawn point where our new player teleported to
                        self.respawn_x = self.player.x
                        self.respawn_y = self.player.y
                    
                self.input.handle_event(event)

            self.input.update_held_input()
            
            # Update and Draw
            self.update()
            self.draw()

        pygame.quit()
             
    # kill_player
    def _kill_player(self):
        if self.player_dead:
            return
        
        self.player_dead = True
        self.deaths += 1
        
        death_x = self.player.rect.centerx
        death_y = self.player.rect.centery

        self.audio.death_sound.play()

        for _ in range(60):
            self.blood_particles.append(BloodParticle(death_x, death_y))
    
    # restart
    def _restart(self):
        self.player.respawn(self.respawn_x, self.respawn_y)
        self.player_dead = False
        self.blood_particles.clear()
        for spike in self.moving_spikes:
            spike.reset()
        for trigger in self.triggers:
            trigger.reset()
        for platform in self.moving_platforms:
            platform.reset()
                
	#-------------------------
	# UPDATES
	# ------------------------
    def update(self):

        self.camera.update(self.player.rect, self.game_map.width, self.game_map.height, self.game_map.camera_mode)

        self._update_moving_platforms()

        if self.input.restart_pressed:
            if not self.player_dead:
                self.deaths += 1
            self._restart()
            return
        
        if not self.player_dead:
            player_in_water = any ( self.player.rect.colliderect(water_rect)
                for water_rect in self.game_map.water )

            current_collisions = (self.game_map.collisions + [platform.rect for platform in self.moving_platforms])

            self.player.update (
                self.input.move_left, 
                self.input.move_right, 
                self.input.jump_pressed, 
                self.input.jump_released, 
                current_collisions, 
                self.game_map.width,
                player_in_water )

            if self.input.shoot_pressed:
                bullet = self.player.shoot()
                self.player.bullets.append(bullet)
                self.audio.shoot_sound.play()

            if self.player.rect.top > self.game_map.height:
                self._kill_player()
            
            self._update_hazards()
            self._update_triggers()
            self._update_moving_spikes()
        
            for coin in self.coins:
                coin.update()
                if not coin.collected and coin.check(self.player.rect):
                    coin.collect()
                    self.audio.coin_sound.play()
                    #print("COIN COLLECTED")
                    if all(coin.collected for coin in self.coins):
                        for warp in self.warps:
                            warp.unlock()
                            #print("WARP UNLOCKED: ", warp.visible)
                        
            for warp in self.warps:
                if warp.check(self.player.rect):
                    self.load_room(warp.target_room)
        
        for particle in self.blood_particles:
            particle.update()

        self._update_saves()

        for bullet in self.player.bullets:
            bullet.update(self.game_map.collisions)
            
        self.player.bullets = [bullet for bullet in self.player.bullets if bullet.active]

        for save in self.saves:
            save.update()

        self.blood_particles = [particle for particle in self.blood_particles if particle.life > 0]

        if self.end_text:
            self.end_text.update()

        # updates only once per second here
        self.second_timer += 1
        if self.second_timer >= self.FPS:
            self.second_timer = 0
            self._update_once_per_second()

        for cloud in self.clouds:
            cloud["x"] -= cloud["drift_speed"]
        
    
    def _update_hazards(self):
        for hazard in self.game_map.hazards:
            if rect_hits_polygon(self.player.rect, hazard["points"]):
                self._kill_player()
                break

    def _update_triggers(self):
        for trigger in self.triggers:
            if not trigger.check(self.player.rect):
                continue
            if trigger.action == "move_spike":
                for spike in self.moving_spikes:
                    if spike.name == trigger.target:
                        spike.activate()
                        break
            trigger.activate()

    def _update_moving_spikes(self):
        for spike in self.moving_spikes:
            spike.update()
            polygon = spike.get_collision_polygon()
            if rect_hits_polygon(self.player.rect, polygon):
                self._kill_player()
                break

    def _update_moving_platforms(self):
        for platform in self.moving_platforms:
            was_riding = platform.player_is_on_top(self.player.rect)
            platform.update()
            if was_riding:
                self.player.move_with_platform(platform.dx, platform.dy)

    def _update_saves(self):
        for save in self.saves:
            if save.shootable:
                for bullet in self.player.bullets:
                    if bullet.active and bullet.rect.colliderect(save.rect):
                        bullet.active = False
                        self.respawn_x = self.player.x
                        self.respawn_y = self.player.y
                        save.activate()
                        self.audio.save_sound.play()
                        break
            else:
                if self.player.rect.colliderect(save.rect):
                    if self.input.shoot_pressed:
                        self.respawn_x = self.player.x
                        self.respawn_y = self.player.y
                        save.activate()
                        self.audio.save_sound.play()

    def _update_once_per_second(self):
        self.elapsed_seconds += 1
        self.input.check_controller_connection()
        self._update_window_stats()

    def _update_window_stats(self):
        hours = self.elapsed_seconds // 3600
        minutes = (self.elapsed_seconds % 3600) // 60
        seconds = self.elapsed_seconds % 60
        time_text = f"{hours}:{minutes:02}:{seconds:02}"
        pygame.display.set_caption(f"{self.TITLE} | Deaths: {self.deaths} | Time: {time_text}")

    def _window_to_game_position(self, position):
        mouse_x, mouse_y = position
        window_width, window_height = pygame.display.get_window_size()
        scale_x = window_width / self.WIDTH
        scale_y = window_height / self.HEIGHT
        scale = min(scale_x, scale_y)
        scaled_width = self.WIDTH * scale
        scaled_height = self.HEIGHT * scale
        offset_x = (window_width - scaled_width) / 2
        offset_y = (window_height - scaled_height) / 2
        game_x = (mouse_x - offset_x) / scale
        game_y = (mouse_y - offset_y) / scale

        if not (0 <= game_x < self.WIDTH):
            return None

        if not (0 <= game_y < self.HEIGHT):
            return None

        return game_x, game_y

	
	#------------------------------------------------
	# DRAW
	#------------------------------------------------
    def draw(self):

        self.background_manager.draw_static_background(self.screen)

        for cloud in self.clouds:
            cloud_screen_x = cloud["x"] - self.camera.x * cloud["parallax"]
            self.screen.blit( cloud["image"], (round(cloud_screen_x), cloud["y"]) )

        if self.parallax_01:
            self._draw_repeating_parallax (
                self.parallax_01, 
                self.game_map.parallax_01_speed, 
                self.game_map.parallax_01_y )
        if self.parallax_02:
            self._draw_repeating_parallax (
                self.parallax_02, 
                self.game_map.parallax_02_speed, 
                self.game_map.parallax_02_y )

        if self.parallax_03:
            self._draw_repeating_parallax (
                self.parallax_03, 
                self.game_map.parallax_03_speed, 
                self.game_map.parallax_03_y )

        self.game_map.draw(self.screen, self.camera.x, self.camera.y)

        self.game_map.draw_hazard_sprites(self.screen,self.camera)

        for bullet in self.player.bullets:
            bullet.draw(self.screen, self.camera)
        
        for particle in self.blood_particles:
            particle.draw(self.screen, self.camera)
            
        for coin in self.coins:
            coin.draw(self.screen, self.camera)
            
        for warp in self.warps:
            warp.draw(self.screen, self.warp_image, self.camera)

        for save in self.saves:
            save.draw(self.screen, self.camera)

        for spike in self.moving_spikes:
            spike.draw(self.screen, self.camera)

        for platform in self.moving_platforms:
            platform.draw(self.screen, self.camera)

        if not self.player_dead:
            self.player.draw(self.screen, self.camera)

        self._draw_water()

        # ---------------------------
        # FOREGROUND
        for tree in self.foreground_trees:
            tree_screen_x = tree["x"] - self.camera.x * 0.8
            self.screen.blit(tree["image"], (tree_screen_x, tree["y"]))
        # ---------------------------
            
        if self.player_dead:
            self._draw_game_over()
	
        #DEBUG
        if self.debug_mode:
            self.game_map.draw_debug_collisions(self.screen,self.camera)
            self.game_map.draw_debug_hazards(self.screen, self.camera)
            self.game_map.draw_debug_saves(self.screen, self.camera)
            self.game_map.draw_debug_collectables(self.screen, self.camera)
            self._draw_debug_info()
            self.player.show_hitbox = True

        #ending room text
        if self.end_text:
            self.end_text.draw(self.screen)


        # drawing the screen to window (for resizable)
        window_width, window_height = pygame.display.get_window_size()
        scale_x = window_width / self.WIDTH
        scale_y = window_height / self.HEIGHT
        scale = min(scale_x, scale_y)
        scaled_width = max(1, int(self.WIDTH * scale))
        scaled_height = max(1, int(self.HEIGHT * scale))
        offset_x = (window_width - scaled_width) // 2
        offset_y = (window_height - scaled_height) // 2
        self.window.fill((0,0,0))
        scaled_screen = pygame.transform.scale(self.screen, (scaled_width, scaled_height))
        # -----------------------------------------------


        self.window.blit(scaled_screen, (offset_x, offset_y))

        pygame.display.flip()

    def _draw_repeating_parallax(self, image, speed, y):
        parallax_x = -self.camera.x * speed
        cycle_width = image.width
        scroll_distance = -parallax_x
        current_offset = scroll_distance % cycle_width
        draw_x = -current_offset
        while draw_x < self.WIDTH:
            self.screen.blit(image, (draw_x, y))
            draw_x += image.width
	
    def _draw_game_over(self):
        game_over_text = self.game_over_font.render("GAME OVER", True, (255, 255, 255))
        restart_text = self.restart_font.render("press 'r' or Y/Triangle to try again", True, (255, 255, 255))
        game_over_rect = game_over_text.get_rect(center=(self.WIDTH // 2, self.HEIGHT // 2 - 45))
        restart_rect = restart_text.get_rect(center=(self.WIDTH // 2, self.HEIGHT // 2 + 30))
        self.screen.blit(game_over_text, game_over_rect)
        pygame.draw.line(self.screen, (255, 255, 255), (self.WIDTH // 2 - 140, self.HEIGHT // 2), (self.WIDTH // 2 + 140, self.HEIGHT // 2), 2)
        self.screen.blit(restart_text, restart_rect)

    def _draw_debug_info(self):
        player_text = self.debug_font.render(
            f"player: {self.player.rect.x}, {self.player.rect.y}",
            True,
            (255, 255, 255) )

        camera_text = self.debug_font.render(
            f"camera: {self.camera.x}, {self.camera.y}",
            True,
            (255, 255, 255) )

        self.screen.blit(player_text, (32, 32))
        self.screen.blit(camera_text, (32, 64))

    def _draw_water(self):
        for water_rect in self.game_map.water:
            draw_rect = water_rect.move(-self.camera.x, -self.camera.y)

            water_surface = pygame.Surface((draw_rect.width, draw_rect.height), pygame.SRCALPHA)

            water_surface.fill((64, 158, 255, 110))

            self.screen.blit(water_surface, draw_rect.topleft)
    
    # ---------------
    # ROOM STUFF
    # ---------------
    def load_room(self, filename, spawn_name="player_start"):
        self.current_room = filename

        # Load the TMX room
        self.game_map = MapLoader(resource_path(f"assets/maps/{filename}"))

        # --------------------------------------------------------
        # Background and parallaxes
        self.background_manager.load_static_background(self.game_map)

        if self.game_map.parallax_01:
            self.parallax_01 = pygame.image.load(resource_path(f"assets/backgrounds/{self.game_map.parallax_01}")).convert_alpha()
        else:
            self.parallax_01 = None

        if self.game_map.parallax_02:
           self.parallax_02 = pygame.image.load(resource_path(f"assets/backgrounds/{self.game_map.parallax_02}")).convert_alpha()
        else:
            self.parallax_02 = None

        if self.game_map.parallax_03:
            self.parallax_03 = pygame.image.load(resource_path(f"assets/backgrounds/{self.game_map.parallax_03}")).convert_alpha()
        else:
            self.parallax_03 = None

        # Foreground trees repeating
        self.foreground_trees = []
        if self.current_room == "parallax01.tmx":
            tree_groups = [ ("treegroup_A.png", 0),
                            ("treegroup_B.png", 270),
                            ("treegroup_C.png", 460),
                            ("treegroup_D.png", 730) ]
            loaded_tree_groups = []
            for filename, tree_x in tree_groups:
                tree_image = pygame.image.load(resource_path(f"assets/backgrounds/{filename}")).convert_alpha()
                tree_image = pygame.transform.scale_by(tree_image, 2.7)
                tree_y = self.HEIGHT - tree_image.get_height() + 15
                loaded_tree_groups.append( (tree_image, tree_x, tree_y) )
            tree_repeat_width = 900
            for repeat in range(5): # this is cheating by making it in range(5) but ...  oh well
                for tree_image, tree_x, tree_y in loaded_tree_groups:
                    repeated_x = tree_x + repeat * tree_repeat_width # repeat is 0 for the first loop and then +1 for each after
                    self.foreground_trees.append({ "image":tree_image, "x":repeated_x, "y":tree_y })

        # Clouds
        self.clouds = []
        if self.current_room == "parallax01.tmx":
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
        # --------------------------------------------


        # ------------
        # Player Spawn
        # ------------
        if spawn_name in self.game_map.spawns: 
            spawn_x, spawn_y = self.game_map.spawns[spawn_name]

            self.respawn_x = spawn_x
            self.respawn_y = spawn_y

            self.player.respawn(spawn_x, spawn_y)
            self.camera.update(self.player.rect, self.game_map.width, self.game_map.height, self.game_map.camera_mode)

        # Room Objects
        self.coins = []
        self.warps = []
        self.saves = []
        self.moving_spikes = []
        self.triggers = []
        self.moving_platforms = []

        for collectable in self.game_map.collectables:
            if collectable["name"] == "coin":
                self.coins.append( Coin(collectable["rect"], self.coin_sheet) )

        for warp_data in self.game_map.warps:
            warp = Warp(
                warp_data["rect"], 
                warp_data["target_room"],
                warp_data["locked"] )
            self.warps.append(warp)

        for save_data in self.game_map.saves:
            self.saves.append(SavePoint(save_data["rect"], self.save_image, self.save_active_image, save_data["shootable"]))

        for spike_data in self.game_map.moving_spikes:
            direction = spike_data["direction"]
            spike = MovingSpike(
                spike_data["name"],
                spike_data["rect"],
                self.spike_images[direction],
                direction,
                spike_data["distance"],
                spike_data["speed"] )
            self.moving_spikes.append(spike)

        for trigger_data in self.game_map.triggers:
            trigger = ActionTrigger(
                trigger_data["rect"],
                trigger_data["action"],
                trigger_data["target"],
                trigger_data["once"] )
            self.triggers.append(trigger)

        for platform_data in self.game_map.moving_platforms:
            platform = MovingPlatform(
                platform_data["name"],
                platform_data["rect"],
                self.moving_platform_image,
                platform_data["direction"],
                platform_data["distance"],
                platform_data["speed"] )
            self.moving_platforms.append(platform)

        if self.current_room == "room_end.tmx":
            self.end_text = ScrollingText(
                [
                    "process finished with exit code 0",
                    "",
                    "",
                    "",
                    "",
                    "That's it for now!",
                    "Thanks for playing!"
                ],
                self.end_font,
                start_y=self.HEIGHT + 32,
                speed=0.75,
                line_spacing=45
            )
        else:
            self.end_text = None

















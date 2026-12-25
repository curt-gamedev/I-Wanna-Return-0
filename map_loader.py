import pygame
from pytmx.util_pygame import load_pygame

class MapLoader:

    def __init__(self, filename):
        self.tmx_data = load_pygame(filename)

        self.width = (self.tmx_data.width * self.tmx_data.tilewidth)
        self.height = (self.tmx_data.height * self.tmx_data.tileheight)

        # Optional background image filename from Tiled map properties
        # If missing, Game draws the default sky-blue background.
        self.background: str | None = self.tmx_data.properties.get("background")
        
        # In Tiled we add a map property (or leave empty for "single rooms" or "camera snapping" rooms (which are based on mapsize))
        self.camera_mode = self.tmx_data.properties.get("camera_mode", "snap") # look for propery camera_mode, "snap" if there is none

        # If our Tiled map properties has this - get it. (if it doesnt we'll get None) 
        self.parallax_01       = self.tmx_data.properties.get("parallax_01")
        self.parallax_01_speed = self.tmx_data.properties.get("parallax_01_speed", 0.00)
        self.parallax_01_y     = self.tmx_data.properties.get("parallax_01_y", 0)

        self.parallax_02       = self.tmx_data.properties.get("parallax_02")
        self.parallax_02_speed = self.tmx_data.properties.get("parallax_02_speed", 0.00)
        self.parallax_02_y     = self.tmx_data.properties.get("parallax_02_y", 0)

        self.parallax_03       = self.tmx_data.properties.get("parallax_03")
        self.parallax_03_speed = self.tmx_data.properties.get("parallax_03_speed", 0.00)
        self.parallax_03_y     = self.tmx_data.properties.get("parallax_03_y", 0)

        self.spawns = {}
        self.collisions = []
        self.hazards = []
        self.hazard_sprites = []
        self.saves = []
        self.collectables = []
        self.warps = []
        self.water = []
        self.moving_spikes = []
        self.triggers = []
        self.moving_platforms = []
        self.clouds = []

        self._load_spawns()
        self._load_collisions()
        self._load_hazards()
        self._load_saves()
        self._load_collectables()
        self._load_warps()
        self._load_water()
        self._load_moving_spikes()
        self._load_triggers()
        self._load_moving_platforms()
        self._load_clouds()
    
    #-----------------------
    # LOADING FROM TMX
    #---------------------
    def _load_spawns(self):
        layer = self._get_layer("Spawns")
        if layer is None:
            return
        for obj in layer:
            self.spawns[obj.name] = (round(obj.x), round(obj.y))
    
    def _load_collisions(self):
        layer = self._get_layer("Collisions")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            self.collisions.append(rect)
	
    def _load_hazards(self):
        '''
        Hazard object
        -- has image? YES
            -- draw sprite
            -- read direction
            -- generate collision
            -- continue
        -- has image? NO
            -- does it have polygon points?
            -- load old manual polygon #SUPER IMPORTANT FOR SOME EDGE CASE SCENARIOS THAT SHOULDNT COLLIDE IN TRADITIONAL FANGAME PHYSICS
        -- has image and collider? 
            YES - use it, 
            YES and NO - use our code to generate our own collider based on 'direction' attribute  
        '''
        layer = self._get_layer("Hazards")
        if layer is None:
            return

        for obj in layer:
            # --------------------------------
            # TILE-OBJECT HAZARDS
            # e.g. automatically placed spikes
            # --------------------------------
            if getattr(obj, "image", None) is not None:

                # Keep world/collider coordinates as floats.
                x = float(obj.x)
                y = float(obj.y)
                width = float(obj.width)
                height = float(obj.height)

                # Original dimensions of the tile image.
                # These come from the tile definition in killers.tsx.
                source_width = float( obj.properties.get("width") or obj.image.get_width() )
                source_height = float( obj.properties.get("height") or obj.image.get_height() )

                # --------------------------------------------------
                # SPRITE
                # --------------------------------------------------

                image = obj.image

                # This also future-proofs us for resized tile objects.
                draw_size = (round(width), round(height))

                if image.get_size() != draw_size:
                    image = pygame.transform.scale(image, draw_size)

                self.hazard_sprites.append ({
                    "name": obj.name,
                    "x": x,
                    "y": y,
                    "width": width,
                    "height": height,
                    "image": image, })

                # ----------------------
                # TILED-DEFINED COLLIDER
                # ----------------------

                colliders = obj.properties.get("colliders")

                if colliders:
                    scale_x = width / source_width
                    scale_y = height / source_height
                    for collider in colliders:
                    # Works for polygons and also normal rectangle colliders.
                        local_points = collider.apply_transformations()
                        polygon = []
                        for point_x, point_y in local_points:
                            world_x = x + float(point_x) * scale_x
                            world_y = y + float(point_y) * scale_y
                            polygon.append((world_x, world_y))
                        self.hazards.append ({
                            "name": obj.name,
                            "points": polygon })
                    # Tiled collider handled this object completely.
                    continue

                # ----------------------------
                # OLD DIRECTION-BASED FALLBACK
                # ----------------------------

                direction = obj.properties.get("direction")            

                # Generate default spike collision
                if direction == "up":
                    polygon = [
                        (x, y + height),
                        (x + width // 2, y),
                        (x + width, y + height) ]
                elif direction == "down":
                    polygon = [
                        (x, y),
                        (x + width // 2, y + height),
                        (x + width, y) ]
                elif direction == "left":
                    polygon = [
                        (x + width, y),
                        (x, y + height // 2),
                        (x + width, y + height) ]
                elif direction == "right":
                    polygon = [
                        (x, y),
                        (x + width, y + height // 2),
                        (x, y + height) ]
                else:
                    polygon = None

                if polygon is not None:
                    self.hazards.append({"name": obj.name, "points": polygon})

                continue

            # --------------------------------
            # MANUALLY DRAWN POLYGON HAZARDS
            # --------------------------------
            if not hasattr(obj, "points"):
                continue
            if not obj.points:
                continue

            polygon = []

            for point in obj.points:
                polygon.append((float(point.x), float(point.y)))

            self.hazards.append({"name": obj.name, "points": polygon})
    
    def _load_saves(self):
        layer = self._get_layer("Saves")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            self.saves.append({"name": obj.name, "rect": rect, "shootable": obj.properties.get("shootable", False)})
            
    def _load_collectables(self):
        layer = self._get_layer("Collectables")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            self.collectables.append({"name": obj.name, "rect": rect})
            
    def _load_warps(self):
        layer = self._get_layer("Warps")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            self.warps.append({
                "name": obj.name, 
                "rect": rect, 
                "target_room": obj.properties.get("target_room"),
                "locked": obj.properties.get("locked", False) })

    def _load_water(self):
        layer = self._get_layer("Water")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            self.water.append(rect)

    def _load_moving_spikes(self):
        layer = self._get_layer("MovingSpikes")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect( round(obj.x), round(obj.y), round(obj.width), round(obj.height) )
            self.moving_spikes.append({
                "name": obj.name,
                "rect": rect,
                "direction": obj.properties.get("direction", "up"),
                "distance": obj.properties.get("distance", 96),
                "speed": obj.properties.get("speed", 4) })


    def _load_triggers(self):
        layer = self._get_layer("Triggers")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect( round(obj.x), round(obj.y), round(obj.width), round(obj.height) )
            self.triggers.append({
                "name": obj.name,
                "rect": rect,
                "action": obj.properties.get("action"),
                "target": obj.properties.get("target"),
                "once": obj.properties.get("once", True)  })

    def _load_moving_platforms(self):
        layer = self._get_layer("MovingPlatforms")
        if layer is None:
            return
        for obj in layer:
            rect = pygame.Rect( round(obj.x), round(obj.y), round(obj.width), round(obj.height) )
            self.moving_platforms.append({
                "name": obj.name,
                "rect": rect,
                "direction": obj.properties.get("direction", "right"),
                "distance": obj.properties.get("distance", 96),
                "speed": obj.properties.get("speed", 2.0) })

    def _load_clouds(self):
        layer = self._get_layer("Clouds")
        if layer is None:
            return
        for obj in layer:
            if not obj.visible or not obj.gid:
                continue
            # Find the original Tiled tile ID
            tiled_gid = self.tmx_data.tiledgidmap[obj.gid]

            # Find the transformation flags associated with this object
            cloud_flags = next ( 
                candidate_flags 
                for gid, candidate_flags in self.tmx_data.gidmap[tiled_gid]
                if gid == obj.gid )

            # COULD BE WRITTEN AS:
            #cloud_flags = None
            #for gid, candidate_flags in self.tmx_data.gidmap[tiled_gid]:
            #    if gid == obj.gid:
            #        cloud_flags = candidate_flags
            #        break

            # Get the cloud image
            image = obj.image

            # Apply horizontal or vertical flipping
            if cloud_flags.flipped_horizontally or cloud_flags.flipped_vertically:
                image = pygame.transform.flip (
                    image,
                    cloud_flags.flipped_horizontally,
                    cloud_flags.flipped_vertically )
                
            size = (max(1, round(obj.width)), max(1, round(obj.height)))
            if image.get_size() != size:
                image = pygame.transform.scale(image, size)
            self.clouds.append({
                "image": image,
                "x": float(obj.x),
                "y": float(obj.y), 
                "parallax": float(obj.properties.get("parallax", 0.90)),
                "drift_speed": float(obj.properties.get("drift_speed", 0.08)), })

    def _get_layer(self, name):
        try:
            return self.tmx_data.get_layer_by_name(name)
        except ValueError:
            return None
    
    #--------------
    # DRAWING
    #---------
            
    def draw(self, screen, camera_x=0, camera_y=0):
        for layer in self.tmx_data.visible_layers:
            if hasattr(layer, "tiles"):
                for x, y, image in layer.tiles():
                    world_x = x * self.tmx_data.tilewidth
                    world_y = y * self.tmx_data.tileheight
                    world_y -= max(0, image.get_height() - self.tmx_data.tileheight)
                    screen_x = world_x - camera_x
                    screen_y = world_y - camera_y
                    screen.blit(image, (screen_x, screen_y) )

    def draw_debug_collisions(self, screen, camera):
        for rect in self.collisions:
            debug_rect = rect.move(-camera.x, -camera.y)
            pygame.draw.rect(screen, (0, 255, 0), debug_rect, 1)

    def draw_debug_hazards(self, screen, camera):
        for hazard in self.hazards:
            points = [
                (x - camera.x, y - camera.y)
                for x, y in hazard["points"] ]
            pygame.draw.polygon(screen, (255, 0, 0), points, 1)
			
    def draw_debug_saves(self,screen, camera):
        for save in self.saves:
            debug_rect = save["rect"].move(-camera.x, -camera.y)
            pygame.draw.rect(screen, (0,0,255), debug_rect, 1)
            
    def draw_debug_collectables(self, screen, camera):
        for collectable in self.collectables:
            debug_rect = collectable["rect"].move(-camera.x, -camera.y)
            pygame.draw.rect(screen, (255, 255, 0), debug_rect, 1)

    def draw_hazard_sprites(self, screen, camera):
        for hazard in self.hazard_sprites:
            draw_x = hazard["x"] - camera.x
            draw_y = hazard["y"] - camera.y

            screen.blit(
                hazard["image"],
                (draw_x, draw_y))



    
			
			
			
			
			
			
			
			
			
			

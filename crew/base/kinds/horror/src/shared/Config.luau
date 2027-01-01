--!strict
-- Everything that makes this YOUR horror game. Change this first.
local Config = {}
Config.Name = "Horror game"
Config.Save = { nights = 0 }
Config.Stats = { { show = "Escapes", key = "wins" } }
Config.Night = { ready = 8, seconds = 300, find = 4, door = 45, results = 7 } -- `find` fuses open the door, for `door` seconds
-- It can't see through walls and it can't see you hide, unless it watched you do it.
Config.Monster = { walk = 9, chase = 17.5, sees = 55, wide = 0.35, catch = 5, forgets = 6, wakes = 20 }
Config.Noise = { run = 45, fuse = 70, box = 90 } -- how far each sound carries, in studs
Config.Player = { walk = 12, run = 19, breath = 6, rest = 4 } -- seconds of running, and seconds to get it all back
Config.Pay = { fuse = 15, escape = 120, try = 10 }
Config.Passes = { double = { id = 0, name = "2x coins", about = "Every night pays twice as much. Forever." } }
Config.Products = { back = { id = 0, name = "Get back up", about = "Come back into this night, once." } }
return Config

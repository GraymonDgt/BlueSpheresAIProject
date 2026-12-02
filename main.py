import copy
import heapq
import sys
import random
import time
from enum import IntEnum
from importlib.resources import contents
from pydoc import resolve

from levelchunks import levelchunks
from levelchunks import ring_amounts

class spheres(IntEnum):
    EMPTY = 0
    RING = 1
    BLUE = 2
    RED = 3
    BUMPER = 4

class action(IntEnum):
    NOTHING = 0
    TURNLEFT = 1
    TURNRIGHT = 2
    JUMP = 3

class facing(IntEnum):
    UP=0
    RIGHT=1
    DOWN = 2
    LEFT = 3

class ClusterType(IntEnum):
    INDIVIDUAL = 0
    SMALL = 1
    RINGABLE = 2
    RINGABLE_RED = 3
    DONUT = 4
    LINE = 5
    ALTERNATING = 6
    S = 7

TEST_CHUNKS = []
player_start = [15, 17]
player_position = [15, 17]
time_taken = 0
ai_mode = False
decision_array = []
jumping = 0

game_array_start = []
game_array = []



def index_alt(l1, v1, v2):
    if v1 < 0 or v2 < 0:
        return spheres.EMPTY

    try:
        return l1[v1][v2]
    except ValueError:
        return spheres.EMPTY

class ClusterArray:
    def __init__(self, contents, total_tiles):
        self.contents = contents
        self.total_tiles = total_tiles

cluster_array = ClusterArray([],  [])

class Cluster:
    def __init__(self, contents, size, cluster_type):
        self.contents = contents
        self.size = size
        self.cluster_type = cluster_type

        # [[least x, least y], [greatest x, least y], [least x, greatest y], [greatest x, greatest y]]
        self.corners = [[contents[0][0], contents[0][1]], [contents[0][0], contents[0][1]],
                        [contents[0][0], contents[0][1]], [contents[0][0], contents[0][1]]]
        self.bounds = [contents[0][0], contents[0][0], contents[0][1], contents[0][1]]
        self.opt_trav = 50
        self.br = [spheres.BLUE, spheres.RING]


        self.checkType(contents[0][0], contents[0][1])

        if self.cluster_type == ClusterType.ALTERNATING: self.resolveAlternating(contents[0][0], contents[0][1])
        elif self.cluster_type == ClusterType.S: self.resolveS(contents[0][0], contents[0][1])
        elif self.cluster_type != ClusterType.INDIVIDUAL: self.resolveCluster(contents[0][0], contents[0][1])

        if len(self.contents) == 1:
            self.cluster_type = ClusterType.INDIVIDUAL
            self.opt_trav = 1

        if self.cluster_type == ClusterType.RINGABLE: self.ring_corner()
        if self.cluster_type == ClusterType.RINGABLE_RED: self.red_corner()

        cluster_array.contents.append(self)
        
    def checkType(self, x, y):
        def prune_adj_list(l1):
            for i in l1:
                if i in cluster_array.total_tiles: l1.pop(i)
            return l1

        #shortcuts for content of spaces relative to x y
        x1i, x2i, = game_array[y][(x + 1) % 32], game_array[y][(x + 2) % 32]
        x1d, x2d, = game_array[y][(x - 1) % 32], game_array[y][(x - 2) % 32]
        y1i, y2i = game_array[(y + 1) % 32][x], game_array[(y + 2) % 32][x]
        y1d, y2d = index_alt(game_array, y - 1, x), index_alt(game_array, y - 2, x)
        xy11i, xy22i = game_array[(y + 1) % 32][(x + 1) % 32], game_array[(y + 2) % 32][(x + 2) % 32]
        xy12i, xy21i = game_array[(y + 2) % 32][(x + 1) % 32], game_array[(y + 1) % 32][(x + 2) % 32]
        xy11d, xy22d = game_array[(y - 1) % 32][(x - 1) % 32], game_array[(y - 2) % 32][(x - 2) % 32]
        xy12d, xy21d = game_array[(y - 2) % 32][(x - 1) % 32], game_array[(y - 1) % 32][(x - 2) % 32]
        x3i, y3i = game_array[y][(x + 3) % 32], game_array[(y + 3) % 32][x]
        xy13i, xy31i = game_array[(y + 1) % 32][(x + 3) % 32], game_array[(y + 3) % 32][(x + 1) % 32]
        xy81i, x8iy1d = game_array[(y + 1) % 32][(x + 8) % 32], game_array[(y -1 ) % 32][(x + 8) % 32]

        #checks for ringable_red clusters
        adj_list = prune_adj_list([x1i, x1d, y1i, y1d])
        if any(i == spheres.RED for i in adj_list) and any(j == spheres.BLUE for j in adj_list):
            self.br = [spheres.BLUE, spheres.RED]
            self.cluster_type = ClusterType.RINGABLE_RED
            return

        #checks for alternating clusters
        adj_list = [x2i, y1i, y2i, xy21i, xy22i]
        adj_list2 = [x1i, xy11i, xy12i]
        if all(i == spheres.RING for i in adj_list) and all(j != spheres.RING for j in adj_list2):
            self.cluster_type = ClusterType.ALTERNATING
            return

        #checks for individual clusters
        adj_list = [x1i, y1i, x1d, y1d]
        if not any(i in self.br for i in adj_list):
            self.cluster_type = ClusterType.INDIVIDUAL
            return

        elif game_array[y][x] == spheres.RING and not any(i == spheres.RING for i in adj_list):
            self.cluster_type = ClusterType.INDIVIDUAL
            return

        #checks for S clusters
        adj_list = [xy11i, xy22i, x3i, y3i]
        adj_list2 = [xy13i, xy31i]
        if all(i == spheres.BLUE for i in adj_list) and not any(i in self.br for i in adj_list2):
            self.cluster_type = ClusterType.S
            return
        adj_list = [x1i, x2i, xy81i]
        adj_list2 = [y1i, y2i, xy11i, xy12i, xy21i, xy22i, x8iy1d]
        if all(i == spheres.BLUE for i in adj_list) and not any(i in self.br for i in adj_list2):
            self.cluster_type = ClusterType.S
            return

            #checks for ringable clusters and remaining ringable_red clusters
        adj_list = [x1i, y1i, xy11i, xy21i, xy12i, xy22i]
        if all(i in [spheres.BLUE, spheres.RED] for i in adj_list):
            if any(j == spheres.RED for j in adj_list):
                self.cluster_type = ClusterType.RINGABLE_RED
                self.br = [spheres.BLUE, spheres.RED]
                return
            else:
                self.cluster_type = ClusterType.RINGABLE
                self.br = [spheres.BLUE]
                return

        #checks for line clusters
        line_check = 0
        for i in [[2, 0, 1, 0, 1, 1, 1, -1], [0, 2, 0, 1, 1, 1, -1, 1], [-2, 0, -1, 0, -1, 1, -1, -1]]:
            if (game_array[(y + i[1]) % 32][(x + i[0]) % 32] in self.br and
                    game_array[(y + i[3]) % 32][(x + i[2]) % 32] in self.br
                    and not game_array[(y+i[5]) % 32][(x + i[4]) % 32] in self.br
                    and not game_array[(y + i[6]) % 32][(x + i[4]) % 32] in self.br):
                if not any(i in cluster_array.total_tiles
                           for i in [[(x + i[0]) % 32, (y + i[1]) % 32], [(x + i[2]) % 32, (y + i[3]) % 32]]):
                    line_check += 1
        if line_check == 1 or line_check == 2:
            self.cluster_type = ClusterType.LINE

        #checks for donut clusters
        adj_list = [game_array[y][x], x1i, y1i, x2i, y2i, xy12i, xy21i, xy22i]
        if all(i == spheres.BLUE for i in adj_list) and xy11i == spheres.RING:
            self.cluster_type = ClusterType.DONUT
            self.opt_trav = 12

        else: self.cluster_type = ClusterType.SMALL

    def find_bounds(self, x, y):
        if x < self.bounds[0]: self.bounds[0] = x
        elif x > self.bounds[1]: self.bounds[1] = x
        if y < self.bounds[2]: self.bounds[2] = y
        elif y > self.bounds[3]: self.bounds[3] = y

    # special cluster detection behavior for S-shapedd clusters
    #Adds ring wings to cluster
    def resolveS(self, x, y):
        e1, e2, e3, e4 = 0, 0, 0, 0

        if all(i == spheres.RING for i in [game_array[(y + 3) % 32][(x + 4) % 32], game_array[(y + 8) % 32][x]]):
            self.corners = [[(x + 10) % 32, y]]
            self.corners.append([(x - 3) % 32, (y + 11) % 32])

            self.contents.append([(x + 10) % 32, (y + 3) % 32])
            self.corners.append([(x + 10) % 32, (y + 3) % 32])
            self.resolveCluster((x + 10) % 32, (y + 3) % 32)

            self.contents.append([(x - 3) % 32, (y + 8) % 32])
            self.corners.append([(x - 3) % 32, (y + 8) % 32])
            self.resolveCluster((x - 3) % 32, (y + 8) % 32)

        elif all(i == spheres.RING for i in [game_array[(y + 3) % 32][x], game_array[(y + 8) % 32][(x + 7) % 32]]):
            self.corners = [[x, y]]
            self.corners.append([(x + 13) % 32, (y + 11) % 32])

            self.contents.append([x, (y + 3) % 32])
            self.corners.append([x, (y + 3) % 32])
            self.resolveCluster(x, (y + 3) % 32)

            self.contents.append([(x + 13) % 32, (y + 8) % 32])
            self.corners.append([(x + 13) % 32, (y + 8) % 32])
            self.resolveCluster((x + 13) % 32, (y + 8) % 32)


        self.resolveCluster(x, y)

        for i in self.corners:
            if game_array[y][(x + 1) % 32] in self.br:
                i.append(facing.RIGHT)
            else: i.append(facing.LEFT)

    def resolveCluster(self, x, y):
        cluster_array.total_tiles.append([x, y])
        # updates corners
        if self.cluster_type != ClusterType.S:
            if x > self.corners[1][0]: self.corners[1] = [x, y]
            if y < self.corners[2][1]: self.corners[2] = [x, y]
            elif y > self.corners[3][1]: self.corners[3] = [x, y]
        self.find_bounds(x, y)

        #adds cardinally adjacent blue spheres and rings to cluster
        if [(x + 1) % 32, y] not in cluster_array.total_tiles and game_array[y][(x + 1) % 32] in self.br:
            self.contents.append([(x + 1) % 32, y])
            self.resolveCluster((x + 1) % 32, y)
        if [x, (y + 1) % 32] not in cluster_array.total_tiles and game_array[(y + 1) % 32][x] in self.br:
            self.contents.append([x, (y + 1) % 32])
            self.resolveCluster(x, (y + 1) % 32)
        if [(x - 1) % 32, y] not in cluster_array.total_tiles and game_array[y][(x - 1) % 32] in self.br:
            self.contents.append([(x - 1) % 32, y])
            self.resolveCluster((x - 1) % 32, y)
        if ([x, (y - 1) % 32] not in cluster_array.total_tiles and
                index_alt(game_array, y - 1, x) in self.br):
            self.contents.append([x, (y - 1) % 32])
            self.resolveCluster(x, (y - 1) % 32)

    #special cluster detection behavior for alternating clusters
    def resolveAlternating(self, x, y):
        x_inc = 2
        y_inc = 1
        x_array = [x]
        while (game_array[y][(x + x_inc) % 32] == spheres.RING and
               game_array[y][(x + x_inc) % 32] not in cluster_array.total_tiles):
            self.contents.append([(x + x_inc) % 32, y])
            self.find_bounds((x + x_inc) % 32, y)
            self.corners[1] = [(x + x_inc) % 32, y]
            cluster_array.total_tiles.append([(x + x_inc) % 32, y])
            x_array.append((x + x_inc) % 32)
            x_inc += 2

        while [game_array[(y + y_inc) % 32][i] for i in x_array].count(spheres.RING) >= 3:
            new_row = [[i, (y + y_inc) % 32] for i in x_array]
            if any(j in cluster_array.total_tiles for j in new_row):
                break

            self.corners[2] = [x, (y + y_inc) % 32]
            self.corners[3] = [x_array[len(x_array) - 1], (y + y_inc) % 32]

            for i in x_array:
                if game_array[(y + y_inc) % 32][i] in self.br:
                    self.contents.append([i, (y + y_inc) % 32])
                    self.find_bounds(i, (y + y_inc) % 32)
                    cluster_array.total_tiles.append([i, (y + y_inc) % 32])
            y_inc += 1

    #finds ideal entry points for ringable clusters
    def ring_corner(self):
        inc = 1 #2
        while [(self.corners[0][0] + inc) % 32, self.corners[0][1]] in self.contents:
            inc += 1
        self.corners[1] = [(self.corners[0][0] + inc - 1) % 32, self.corners[0][1]]
        self.size[0] = inc

        inc = 1 #2
        while [self.corners[0][0], (self.corners[0][1] + inc) % 32] in self.contents:
            inc += 1
        self.corners[2] = [self.corners[0][0], (self.corners[0][1] + inc - 1) % 32]
        self.size[1] = inc

        self.corners[3] = [(self.corners[0][0] + self.size[0] - 1) % 32, (self.corners[0][1] + self.size[1] - 1) % 32]

        length = min(self.size[0], self.size[1])
        width = max(self.size[0], self.size[1])

        self.opt_trav = (length * width) + (4 * length) + (2 * width) - 3

    #finds ideal entry points for ringable_red clusters
    def red_corner(self):
        self.corners = []
        self.contents.sort()
        sphere_arr = [game_array[i[1]][i[0]] for i in self.contents]

        #finds ideal entry points on a 3 red structure
        if sphere_arr.count(spheres.RED) == 3:
            self.opt_trav = 18
            for i in range(len(sphere_arr)):
                adj_list = [game_array[self.contents[i][1]][self.contents[i][0] + 1],
                            game_array[self.contents[i][1] + 1][self.contents[i][0]],
                            game_array[self.contents[i][1]][self.contents[i][0] - 1],#Perhaps prune list, move function
                            game_array[self.contents[i][1] - 1][self.contents[i][0]]]
                if (sphere_arr[i] == spheres.BLUE and adj_list.count(spheres.RED) == 1
                        and adj_list.count(spheres.BLUE) == 1):
                    self.corners.append(self.contents[i])

        # finds ideal entry points on a 5 red structure
        elif sphere_arr.count(spheres.RED) == 5:
            self.opt_trav = 17
            x, y = self.contents[len(self.contents) // 2][0], self.contents[len(self.contents) // 2][1]

            adj_list = [[x + 1, y], [x, y + 1], [x - 1, y], [x, y - 1]]
            for i in adj_list:
                if game_array[i[1]][i[0]] == spheres.BLUE:
                    self.corners.append(i)

def setupArray(randomize_level):
    game_array_l = [
        [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
        [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 2, 2, 0, 0, 0, 4, 4, 0, 0, 0, 2, 2, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 2, 2, 0, 0, 0, 4, 4, 0, 0, 0, 2, 2, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 2, 4, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 4, 2, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 2, 2, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 2, 2, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 4, 2, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 2, 4, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 2, 2, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 2, 2, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 2, 4, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 4, 2, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 2, 2, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 2, 2, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 4, 2, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 2, 4, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 4, 4, 2, 4, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 4, 2, 4, 4, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 2, 2, 0, 0, 0, 4, 4, 0, 0, 0, 2, 2, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 2, 2, 0, 0, 0, 4, 4, 0, 0, 0, 2, 2, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 2, 2, 2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
        [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]

    ]
    #define a bunch of 16x16 chunks

    #randomly pick 4
    global rings_left
    rings_left = 64
    #combine into game_array

    global player_position
    if randomize_level:
        rings_left = 0
        r1 = TEST_CHUNKS[0] if TEST_CHUNKS else random.randint(0,len(levelchunks)-1)
        rings_left += ring_amounts[r1]
        for i in range(0,16):
            for j in range(0,16):
                game_array_l[i][j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    player_position = [j,i]
                    game_array_l[i][j] = 0

        r1 = TEST_CHUNKS[1] if TEST_CHUNKS else random.randint(0,len(levelchunks)-1)
        rings_left += ring_amounts[r1]
        for i in reversed(range(0,16)):
            for j in range(0,16):
                game_array_l[31-i][j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    game_array_l[31-i][j] = 0


        r1 = TEST_CHUNKS[2] if TEST_CHUNKS else random.randint(0,len(levelchunks)-1)
        rings_left += ring_amounts[r1]
        for i in range(0,16):
            for j in reversed(range(0,16)):
                game_array_l[i][31-j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    game_array_l[i][31-j] = 0
        r1 = TEST_CHUNKS[3] if TEST_CHUNKS else random.randint(0,len(levelchunks)-1)
        rings_left += ring_amounts[r1]
        for i in reversed(range(0,16)):
            for j in reversed(range(0,16)):
                game_array_l[31-i][31-j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    game_array_l[31-i][31-j] = 0

    return game_array_l

def resolveCurrentSpace(affected_space):
    global game_array
    global rings_left
    global jumping
    xg = affected_space[0]
    yg = affected_space[1]
    if game_array[yg][xg] == spheres.RED:
        if ai_mode:
            return False
        else:
            print("You touched a red sphere! (don't do that)")
            quit()
    if game_array[yg][xg] == 2:
        game_array[yg][xg] = 3
        convertLoopsToRings(affected_space)
    if game_array[yg][xg] == spheres.RING:
        game_array[yg][xg] = spheres.EMPTY
        rings_left -= 1
    if game_array[yg][xg] == spheres.BUMPER:
        if player_facing == facing.UP:
            player_position[1]+=1
        elif player_facing == facing.DOWN:
            player_position[1]-=1
        elif player_facing == facing.LEFT:
            player_position[0] += 1
        elif player_facing == facing.RIGHT:
            player_position[0]-=1

    return True

def countSpheresRemaining():
    global game_array
    return sum(row.count(spheres.BLUE) for row in game_array)


def spheresToRings(list):
    topleft = list[0]
    topright = list[0]
    botleft = list[0]
    botright = list[0]
    for i in list:
        if game_array[i[1]][i[0]] == spheres.BLUE:
            return

        if i[0] >= topright[0] and i[1] <= topright[1]:
            topright = i

        if i[0] <= topleft[0] and i[1] <= topleft[1]:
            topleft = i

        if i[0] >= botright[0] and i[1] >= botright[1]:
            botright = i

        if i[0] <= botleft[0] and i[1] >= botleft[1]:
            botleft = i


    #grab the highest 2/lowest 2 corners
    invertx = False
    inferty = False
    if abs(topleft[0]-topright[0]) <16:
        pass #check for blue spheres in specified areas
    else:
        invertx = True
    if abs(botleft[1] - topleft[1]) < 16:
        pass
    else:
        inverty = True

    if invertx:
        pass
    else:
        if game_array[topleft[1]+1][topleft[0]+1] != spheres.BLUE:
            return
        if game_array[topright[1]+1][topright[0]-1] != spheres.BLUE:
            return
        if game_array[botleft[1]-1][botleft[0]+1] != spheres.BLUE:
            return
        if game_array[botright[1]-1][botright[0]-1] != spheres.BLUE:
            return

    floodstart = copy.deepcopy(topleft)
    floodstart[0]+= 1
    floodstart[1]+= 1
    floodFillRings(floodstart)



    for i in list:
        game_array[i[1]][i[0]] = spheres.RING


def floodFillRings(start):
    start[0]%=32
    start[1] %= 32
    newstart = start
    game_array[start[1]][start[0]] = spheres.RING
    if game_array[start[1]][start[0]+1] == spheres.BLUE:
        newstart[0]+=1
        floodFillRings(newstart)
        newstart[0]-=1
    if game_array[start[1]][start[0] - 1] == spheres.BLUE:
        newstart[0]-=1
        floodFillRings(newstart)
        newstart[0]+=1


    if game_array[start[1]+1][start[0]] == spheres.BLUE:
        newstart[1]+=1
        floodFillRings(newstart)
        newstart[1]-=1

    if game_array[start[1]-1][start[0]] == spheres.BLUE:
        newstart[1]-=1
        floodFillRings(newstart)
        newstart[1]+=1




def convertLoopsToRings(starting_space):
    starting_space[0] %= 32
    starting_space[1] %= 32
    points_in_loop.append(starting_space)
    if not cornersPossible(starting_space):
        return
    start_copy = copy.deepcopy(starting_space)
    start_copy[1]-=1
    recursiveRingCheck(starting_space,start_copy,action.NOTHING,facing.UP)#UP

    start_copy = copy.deepcopy(starting_space)
    start_copy[1]+=1
    recursiveRingCheck(starting_space,start_copy,action.NOTHING,facing.DOWN)#DOWN

    start_copy = copy.deepcopy(starting_space)
    start_copy[0]+=1
    recursiveRingCheck(starting_space,start_copy,action.NOTHING,facing.RIGHT)#RIGHT

    start_copy = copy.deepcopy(starting_space)
    start_copy[0]-=1
    recursiveRingCheck(starting_space,start_copy,action.NOTHING,facing.LEFT)#LEFT



def cornersPossible(starting_space):
    sx, sy = starting_space[0], starting_space[1]
    seen = {(sx, sy)}
    stack = [(sx, sy)]
    lo = hi = sx
    tl = tr = bl = br = False
    while stack:
        x, y = stack.pop()
        lo = min(lo, x)
        hi = max(hi, x)
        if game_array[(y + 1) % 32][(x + 1) % 32] == spheres.BLUE: tl = True
        if game_array[(y + 1) % 32][(x - 1) % 32] == spheres.BLUE: tr = True
        if game_array[(y - 1) % 32][(x + 1) % 32] == spheres.BLUE: bl = True
        if game_array[(y - 1) % 32][(x - 1) % 32] == spheres.BLUE: br = True
        for nx, ny in (((x + 1) % 32, y), ((x - 1) % 32, y), (x, (y + 1) % 32), (x, (y - 1) % 32)):
            if (nx, ny) not in seen and game_array[ny][nx] == spheres.RED:
                seen.add((nx, ny))
                stack.append((nx, ny))
    if hi - lo >= 16:
        return True
    return tl and tr and bl and br


def startReachable(starting_space, current_space):
    goal = (starting_space[0], starting_space[1])
    blocked = {(p[0], p[1]) for p in points_in_loop}
    start = (current_space[0], current_space[1])
    seen = {start}
    stack = [start]
    while stack:
        x, y = stack.pop()
        for nx, ny in (((x + 1) % 32, y), ((x - 1) % 32, y), (x, (y + 1) % 32), (x, (y - 1) % 32)):
            if (nx, ny) == goal:
                return True
            if (nx, ny) in seen or (nx, ny) in blocked:
                continue
            if game_array[ny][nx] == spheres.RED:
                seen.add((nx, ny))
                stack.append((nx, ny))
    return False


def recursiveRingCheck(starting_space,current_space,last_action,last_direction):
    starting_space[0] %= 32
    starting_space[1] %= 32
    current_space[0] %= 32
    current_space[1] %= 32
    if current_space == starting_space:
        spheresToRings(points_in_loop)
    if game_array[current_space[1]][current_space[0]] != spheres.RED:
        return
    if current_space in points_in_loop:
        return
    points_in_loop.append(current_space)
    if not startReachable(starting_space, current_space):
        points_in_loop.pop()
        return
    # check direction
    if last_direction == facing.UP:

        if game_array[(current_space[1]-1) % 32][current_space[0]] == 3:
            start_copy = copy.deepcopy(current_space)
            start_copy[1] -=1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.UP)

        if game_array[current_space[1]][(current_space[0]-1) % 32] == 3:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.LEFT)

        if game_array[current_space[1]][(current_space[0]+1) % 32] == 3:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.RIGHT)

    if last_direction == facing.DOWN:
        if game_array[(current_space[1]+1) % 32][current_space[0]] == spheres.RED:
            start_copy = copy.deepcopy(current_space)
            start_copy[1] += 1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.DOWN)

        if game_array[current_space[1]][(current_space[0]-1) % 32] == spheres.RED:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.LEFT)

        if game_array[current_space[1]][(current_space[0]+1) % 32] == spheres.RED:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.RIGHT)

    if last_direction == facing.LEFT:
        if game_array[current_space[1]][(current_space[0]-1) % 32] == spheres.RED:
            start_copy = copy.deepcopy(current_space)
            start_copy[0] -= 1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.LEFT)

        if game_array[(current_space[1]+1) % 32][current_space[0]] == spheres.RED:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.DOWN)

        if game_array[(current_space[1]-1) % 32][current_space[0]] == spheres.RED:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.UP)


    if last_direction == facing.RIGHT:
        if game_array[current_space[1]][(current_space[0]+1) % 32] == spheres.RED:
            start_copy = copy.deepcopy(current_space)
            start_copy[0] += 1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.RIGHT)

        if game_array[(current_space[1]+1) % 32][current_space[0]] == spheres.RED:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.DOWN)


        if game_array[(current_space[1]-1) % 32][current_space[0]] == spheres.RED:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.UP)

    points_in_loop.pop()




def moveForward():
    global player_facing
    match player_facing:
        case facing.UP:
            player_position[1] -=1
            player_position[1] %= 32
        case facing.RIGHT:
            player_position[0] += 1
            player_position[0] %= 32
        case facing.DOWN:
            player_position[1] +=1
            player_position[1] %= 32
        case facing.LEFT:
            player_position[0] -= 1
            player_position[0] %= 32

def decideAction():
    global ai_mode, game_array, player_position, player_facing

    if ai_mode:
        return next_ai_action()

    print(decision_array)
    decision = input(f"\033[0mSPHERES:{countSpheresRemaining()} RINGS:{rings_left} TIME: {time_taken} INPUT:")
    decision_array.append(decision)

    if "ai" in decision:
        if start_ai():
            return next_ai_action()
        return action.NOTHING

    if "l" in decision or "4" in decision:
        return action.TURNLEFT
    if "r" in decision or "6" in decision:
        return action.TURNRIGHT
    if "j" in decision:
        return action.JUMP
    if "!!!" in decision:
        game_array = copy.deepcopy(game_array_start)
        player_facing = facing.UP
        player_position = [player_start[0], (player_start[1] + 1) % 32]
    else:return action.NOTHING


AI_BEAM_WIDTH = 24
AI_STEP_DELAY = 0.05
LOSS_PENALTY = 40
RECIPE_CACHE = {}
ai_plan = []
ai_index = 0

DX = [0, 1, 0, -1]
DY = [-1, 0, 1, 0]
N1 = [[((p % 32 + DX[f]) % 32) + ((p // 32 + DY[f]) % 32) * 32 for p in range(1024)] for f in range(4)]
N2 = [[((p % 32 + 2 * DX[f]) % 32) + ((p // 32 + 2 * DY[f]) % 32) * 32 for p in range(1024)] for f in range(4)]
A_FWD, A_LEFT, A_RIGHT, A_JUMP = 0, 1, 2, 3
ACT_CHARS = "FLRJ"

LOOP_BUDGETS = (3000, 20000)
AI_TIME_LIMIT = 120
plan_deadline = 0
LOOP_BUDGET = LOOP_BUDGETS[0]
BEAM_STATS = {}
loop_calls = 0


class LoopBudget(IndexError):
    pass


class PlanTimeout(Exception):
    pass


def set_loop_budget(n):
    global LOOP_BUDGET
    LOOP_BUDGET = n


def install_loop_guard():
    global recursiveRingCheck, convertLoopsToRings
    inner_check, inner_convert = recursiveRingCheck, convertLoopsToRings

    def check(*args):
        global loop_calls
        loop_calls += 1
        if loop_calls > LOOP_BUDGET:
            raise LoopBudget()
        return inner_check(*args)

    def convert(start):
        global loop_calls
        loop_calls = 0
        return inner_convert(start)

    recursiveRingCheck, convertLoopsToRings = check, convert
    return inner_check, inner_convert


def remove_loop_guard(saved):
    global recursiveRingCheck, convertLoopsToRings
    recursiveRingCheck, convertLoopsToRings = saved


class Target:
    def __init__(self, tiles, empty_goal, free, cluster):
        self.tiles = tiles
        self.empty_goal = empty_goal
        self.free = free
        self.cluster = cluster
        self.arrivals = {}
        self.recipes = {}
        self.min_cost = 0
        self.ring_yield = 0
        self.has_blue = False
        self.tail_loss = 0


class Recipe:
    def __init__(self, cost, exit_state, actions, final, rings, win_cost, win_len, win_rings):
        self.cost = cost
        self.exit = exit_state
        self.actions = actions
        self.final = final
        self.rings = rings
        self.win_cost = win_cost
        self.win_len = win_len
        self.win_rings = win_rings


def save_state():
    return (game_array, list(player_position), player_facing, time_taken, rings_left, jumping, ai_mode)


def restore_state(s):
    global game_array, player_facing, time_taken, rings_left, jumping, ai_mode
    game_array, pp, player_facing, time_taken, rings_left, jumping, ai_mode = s
    player_position[0], player_position[1] = pp
    del points_in_loop[:]


def cell_value(x, y):
    return int(game_array[y % 32][x % 32])


def scratch_board(tiles):
    base = [r[:] for r in game_array]
    occupied = set()
    for (x, y) in tiles:
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                occupied.add(((x + dx) % 32, (y + dy) % 32))
    for (dx_, dy_) in [(16, 16), (16, 0), (0, 16), (8, 8), (24, 24), (8, 24), (24, 8)]:
        q = ((tiles[0][0] + dx_) % 32, (tiles[0][1] + dy_) % 32)
        if q not in occupied:
            base[q[1]][q[0]] = spheres.BLUE
            break
    return base


def solve_cluster(tiles, empty_goal, entry, slack=2, weight=1.0, node_cap=400000, allow_jump=True):
    global game_array, player_facing, time_taken, rings_left, jumping, ai_mode
    saved = save_state()
    pp = player_position
    tl = [tuple(t) for t in tiles]
    tindex = {t: i for i, t in enumerate(tl)}
    base = scratch_board(tl)
    ga = [r[:] for r in base]
    ex, ey, ef = entry
    perf = [False, False]
    BL, RG, RD, EM, BP = int(spheres.BLUE), int(spheres.RING), int(spheres.RED), int(spheres.EMPTY), int(spheres.BUMPER)
    try:
        game_array = ga
        ai_mode = True
        jumping = 0
        pp[0], pp[1] = (ex - DX[ef]) % 32, (ey - DY[ef]) % 32
        player_facing = facing(ef)
        time_taken = 0
        rings_left = 100000
        execute(0, False, 0, perf, action.NOTHING)
        start_vals = tuple(int(ga[y][x]) for (x, y) in tl)
        for (x, y) in tl:
            ga[y][x] = base[y][x]
        start = (ex, ey, ef, start_vals)
        empty_idx = [tindex[tuple(t)] for t in empty_goal]
        margin = {}
        for (x, y) in tl:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = ((x + dx) % 32, (y + dy) % 32)
                    if q not in tindex and q not in margin:
                        margin[q] = int(base[q[1]][q[0]])

        eset = set(tuple(t) for t in empty_goal)
        double = [False] * len(tl)
        for i in empty_idx:
            x, y = tl[i]
            inner = all(((x + dx) % 32, (y + dy) % 32) in eset for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            double[i] = not inner
        eidx = set(empty_idx)
        W = []
        for i in range(len(tl)):
            W.append((0, 1, 2 if double[i] else 1, 1 if i in eidx else 0, 0))

        def hval(vals):
            return sum([w[v] for w, v in zip(W, vals)])

        def is_goal(vals):
            if BL in vals or RG in vals:
                return False
            for i in empty_idx:
                if vals[i] != EM:
                    return False
            return True

        cells = list(tl)
        cindex = dict(tindex)
        for q, v in margin.items():
            if v == EM:
                cindex[q] = len(cells)
                cells.append(q)
        ntile = len(tl)
        adj = []
        jadj = []
        for (cx, cy) in cells:
            a1 = []
            a2 = []
            for d in range(4):
                q = ((cx + DX[d]) % 32, (cy + DY[d]) % 32)
                if q in cindex:
                    a1.append(cindex[q])
                q2 = ((cx + 2 * DX[d]) % 32, (cy + 2 * DY[d]) % 32)
                if q2 in cindex:
                    a2.append(cindex[q2])
            adj.append(a1)
            jadj.append(a2)
        interior = [i for i in empty_idx if not double[i]]

        def viable(vals, pos):
            for i in interior:
                if vals[i] == RD:
                    return False
            start_i = cindex.get(pos)
            if start_i is None:
                return True
            seen = bytearray(len(cells))
            seen[start_i] = 1
            stack = [start_i]
            while stack:
                c = stack.pop()
                for n in adj[c]:
                    if not seen[n] and (n >= ntile or vals[n] != RD or n in eidx):
                        seen[n] = 1
                        stack.append(n)
                if allow_jump:
                    for n in jadj[c]:
                        if not seen[n] and (n >= ntile or vals[n] != RD or n in eidx):
                            seen[n] = 1
                            stack.append(n)
            for i in range(ntile):
                v = vals[i]
                if (v == BL or v == RG) and not seen[i]:
                    return False
            return True

        tcoords = tl

        def hdist(vals, pos):
            best = 99
            px, py = pos
            for i in range(ntile):
                if vals[i] == BL or vals[i] == RG:
                    cx, cy = tcoords[i]
                    dx = abs(cx - px)
                    dy = abs(cy - py)
                    d = min(dx, 32 - dx) + min(dy, 32 - dy)
                    if d < best:
                        best = d
            return best - 1 if 1 < best < 99 else 0

        acts = [action.NOTHING, action.TURNLEFT, action.TURNRIGHT]
        if allow_jump:
            acts.append(action.JUMP)
        bestt = {start: 0}
        parent = {start: None}
        heap = [(weight * hval(start_vals), 0, 0, start)]
        counter = 0
        goals = []
        best_goal = None
        nodes = 0
        while heap:
            f_, ntcur, _, st = heapq.heappop(heap)
            tcur = -ntcur
            if bestt[st] != tcur:
                continue
            if best_goal is not None and tcur > best_goal + slack:
                break
            x, y, f, vals = st
            if is_goal(vals):
                goals.append((tcur, st))
                if best_goal is None:
                    best_goal = tcur
                continue
            for a in acts:
                nodes += 1
                if nodes > node_cap:
                    raise RuntimeError('node cap')
                nf = f
                if a == action.TURNLEFT:
                    nf = (f - 1) % 4
                elif a == action.TURNRIGHT:
                    nf = (f + 1) % 4
                cost = 1 if a == action.NOTHING else 2
                if a == action.JUMP:
                    nx, ny = (x + 2 * DX[nf]) % 32, (y + 2 * DY[nf]) % 32
                    if (nx, ny) in tindex:
                        if vals[tindex[(nx, ny)]] == RD:
                            continue
                    elif margin.get((nx, ny)) != EM:
                        continue
                else:
                    nx, ny = (x + DX[nf]) % 32, (y + DY[nf]) % 32
                    if (nx, ny) in tindex:
                        if vals[tindex[(nx, ny)]] == RD:
                            continue
                    else:
                        mv = margin.get((nx, ny))
                        if mv is None or mv == RD or mv == BL or mv == RG:
                            continue
                        if mv == BP and a == action.NOTHING:
                            continue
                for (cx, cy), v in zip(tl, vals):
                    ga[cy][cx] = v
                pp[0], pp[1] = x, y
                player_facing = facing(f)
                time_taken = 0
                del points_in_loop[:]
                try:
                    alive = execute(0, False, 0, perf, a)
                except IndexError:
                    alive = False
                nvals = tuple([int(ga[cy][cx]) for (cx, cy) in tl])
                npos = (pp[0] % 32, pp[1] % 32)
                nface = int(player_facing)
                for (cx, cy) in tl:
                    ga[cy][cx] = base[cy][cx]
                if not alive or ga != base:
                    if ga != base:
                        game_array = ga = [r[:] for r in base]
                    continue
                ns = (npos[0], npos[1], nface, nvals)
                nt = tcur + cost
                if ns in bestt and bestt[ns] <= nt:
                    continue
                if (nvals != vals or a == action.JUMP) and not viable(nvals, npos):
                    continue
                bestt[ns] = nt
                parent[ns] = (st, a)
                counter += 1
                heapq.heappush(heap, (nt + weight * (hval(nvals) + hdist(nvals, npos)), -nt, counter, ns))
        results = []
        seen_exit = set()
        for (gt, st) in sorted(goals, key=lambda g: g[0]):
            ek = st[:3]
            if ek in seen_exit:
                continue
            seen_exit.add(ek)
            seq = []
            cur = st
            while parent[cur] is not None:
                cur, a = parent[cur]
                seq.append(int(a))
            seq.reverse()
            results.append((gt, st[:3], seq))
        return results, nodes
    finally:
        restore_state(saved)


def target_frame(tiles):
    x0, y0 = tiles[0]
    rx = min((x - x0 + 16) % 32 - 16 for (x, y) in tiles)
    ry = min((y - y0 + 16) % 32 - 16 for (x, y) in tiles)
    return (x0 + rx) % 32, (y0 + ry) % 32


def rel_pos(x, y, frame):
    dx = (x - frame[0]) % 32
    dy = (y - frame[1]) % 32
    return (dx - 32 if dx > 20 else dx), (dy - 32 if dy > 20 else dy)


def abs_pos(dx, dy, frame):
    return (frame[0] + dx) % 32, (frame[1] + dy) % 32


def tile_components(tile_set):
    left = set(tile_set)
    out = []
    while left:
        start = left.pop()
        comp = [start]
        stack = [start]
        while stack:
            x, y = stack.pop()
            for d in range(4):
                q = ((x + DX[d]) % 32, (y + DY[d]) % 32)
                if q in left:
                    left.discard(q)
                    comp.append(q)
                    stack.append(q)
        out.append(sorted(comp))
    return out


def solid_windows(tile_list):
    ts = set(tile_list)
    out = set()
    for (x, y) in ts:
        win = [((x + dx) % 32, (y + dy) % 32) for dx in range(3) for dy in range(3)]
        if all(w in ts and game_array[w[1]][w[0]] == spheres.BLUE for w in win):
            out.update(win)
    return sorted(out)


def detect_clusters():
    cluster_array.contents[:] = []
    cluster_array.total_tiles[:] = []
    for y in range(32):
        for x in range(32):
            if game_array[y][x] == spheres.BLUE or game_array[y][x] == spheres.RING:
                if [x, y] not in cluster_array.total_tiles:
                    Cluster([[x, y]], [1, 1], ClusterType.INDIVIDUAL)


def build_targets():
    claimed = set()
    targets = []
    order = sorted(cluster_array.contents, key=lambda c: c.cluster_type == ClusterType.INDIVIDUAL)
    for cl in order:
        keep = (spheres.BLUE, spheres.RING, spheres.RED) if cl.cluster_type == ClusterType.RINGABLE_RED else (spheres.BLUE, spheres.RING)
        tiles = []
        for t in cl.contents:
            q = (t[0] % 32, t[1] % 32)
            if q not in claimed and q not in tiles and game_array[q[1]][q[0]] in keep:
                tiles.append(q)
        claimed.update(tiles)
        parts = tile_components(tiles)
        cl.targets = []
        for part in parts:
            if len(part) == 1:
                free = game_array[part[0][1]][part[0][0]] in (spheres.BLUE, spheres.RING)
                tg = Target(part, [], free, cl)
            else:
                if cl.cluster_type == ClusterType.RINGABLE_RED:
                    goal = list(part)
                else:
                    goal = solid_windows(part)
                tg = Target(part, goal, False, cl)
            tg.has_blue = any(game_array[y][x] == spheres.BLUE for (x, y) in part)
            targets.append(tg)
            cl.targets.append(tg)
    return targets


def entry_options(tg):
    tiles = set(tg.tiles)
    allow_jump = len(tiles) <= 20
    out = {}
    for (x, y) in tg.tiles:
        if cell_value(x, y) not in (spheres.BLUE, spheres.RING):
            continue
        for f in range(4):
            opts = []
            px, py = (x - DX[f]) % 32, (y - DY[f]) % 32
            if (px, py) not in tiles and cell_value(px, py) == spheres.EMPTY:
                p = py * 32 + px
                opts.append((p * 4 + f, 1, A_FWD))
                opts.append((p * 4 + (f + 1) % 4, 2, A_LEFT))
                opts.append((p * 4 + (f - 1) % 4, 2, A_RIGHT))
            if allow_jump:
                qx, qy = (x - 2 * DX[f]) % 32, (y - 2 * DY[f]) % 32
                if (qx, qy) not in tiles and cell_value(qx, qy) == spheres.EMPTY and (px, py) not in tiles and cell_value(px, py) != spheres.EMPTY:
                    opts.append(((qy * 32 + qx) * 4 + f, 2, A_JUMP))
            if opts:
                out[(x, y, f)] = opts
    return out


def replay_recipe(tiles, entry, actions):
    global game_array, player_facing, time_taken, rings_left, jumping, ai_mode
    saved = save_state()
    pp = player_position
    try:
        base = scratch_board(tiles)
        ga = [r[:] for r in base]
        game_array = ga
        ai_mode = True
        jumping = 0
        ex, ey, ef = entry
        pp[0], pp[1] = (ex - DX[ef]) % 32, (ey - DY[ef]) % 32
        player_facing = facing(ef)
        rings_left = 100000
        time_taken = 0
        del points_in_loop[:]
        perf = [False, False]
        execute(0, False, 0, perf, action.NOTHING)
        time_taken = 0

        def blue_in():
            return any(ga[y][x] == spheres.BLUE for (x, y) in tiles)

        win_cost = 0 if not blue_in() else None
        win_len = 0
        win_rings = 100000 - rings_left
        for i, a in enumerate(actions):
            del points_in_loop[:]
            execute(0, False, 0, perf, action(a))
            if win_cost is None and not blue_in():
                win_cost = time_taken
                win_len = i + 1
                win_rings = 100000 - rings_left
        if win_cost is None:
            win_cost = time_taken
            win_len = len(actions)
            win_rings = 100000 - rings_left
        final = {t: int(ga[t[1]][t[0]]) for t in tiles}
        return final, 100000 - rings_left, time_taken, (win_cost, win_len, win_rings), (pp[0] % 32, pp[1] % 32, int(player_facing))
    finally:
        restore_state(saved)


def solve_entry(tiles, goal, entry):
    schedule = ((1.0, 40000), (1.5, 100000), (2.5, 200000), (5.0, 300000))
    if len(tiles) > 12:
        schedule = schedule[1:]
    for w, cap in schedule:
        try:
            res, _ = solve_cluster(tiles, goal, entry, slack=2 if w == 1.0 else 1, weight=w, node_cap=cap)
        except RuntimeError:
            continue
        return res
    return []


def compute_recipes(tg):
    tg.arrivals = entry_options(tg)
    tiles = tg.tiles
    frame = target_frame(tiles)
    tset = set(tiles)
    margin = set()
    for (x, y) in tiles:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = ((x + dx) % 32, (y + dy) % 32)
                if q not in tset:
                    margin.add(q)
    sig = (tuple(sorted(rel_pos(x, y, frame) + (cell_value(x, y),) for (x, y) in tiles)),
           tuple(sorted(rel_pos(x, y, frame) + (cell_value(x, y),) for (x, y) in margin)),
           tuple(sorted(rel_pos(x, y, frame) for (x, y) in tg.empty_goal)),
           tuple(sorted(rel_pos(x, y, frame) + (f,) for (x, y, f) in tg.arrivals)))
    cached = RECIPE_CACHE.get(sig)
    tg.recipes = {}
    if cached is None:
        cached = {}
        for entry in tg.arrivals:
            ex, ey, ef = entry
            if len(tiles) == 1:
                v = cell_value(ex, ey)
                final = {tiles[0]: int(spheres.RED) if v == spheres.BLUE else int(spheres.EMPTY)}
                rings = 1 if v == spheres.RING else 0
                res = [(0, entry, [])]
                singles = [(res[0], final, rings, (0, 0, rings))]
            else:
                res = solve_entry(tiles, tg.empty_goal, entry)
                singles = []
                for (cost, ex_state, acts) in res:
                    final, rings, tt, win, endst = replay_recipe(tiles, entry, acts)
                    singles.append(((cost, ex_state, acts), final, rings, win))
            rel_entry = rel_pos(ex, ey, frame) + (ef,)
            lst = []
            for ((cost, ex_state, acts), final, rings, win) in singles:
                lst.append((cost, rel_pos(ex_state[0], ex_state[1], frame) + (ex_state[2],), list(acts),
                            {rel_pos(t[0], t[1], frame): v for t, v in final.items()}, rings, win))
            if lst:
                cached[rel_entry] = lst
        RECIPE_CACHE[sig] = cached
    for entry in list(tg.arrivals):
        ex, ey, ef = entry
        lst = cached.get(rel_pos(ex, ey, frame) + (ef,))
        if not lst:
            del tg.arrivals[entry]
            continue
        recs = []
        for (cost, rel_exit, acts, final_rel, rings, win) in lst:
            ax, ay = abs_pos(rel_exit[0], rel_exit[1], frame)
            final = {abs_pos(k[0], k[1], frame): v for k, v in final_rel.items()}
            recs.append(Recipe(cost, (ax, ay, rel_exit[2]), acts, final, rings, win[0], win[1], win[2]))
        tg.recipes[entry] = recs
    if tg.recipes:
        allr = [r for rs in tg.recipes.values() for r in rs]
        tg.min_cost = min(r.cost for r in allr)
        best = min(allr, key=lambda r: r.cost)
        tg.ring_yield = max(r.rings for r in allr)
        tg.tail_loss = min(r.rings - r.win_rings for r in allr)
    return tg


def travel_search(bd, pos, face, free, claimed=frozenset()):
    wk = bytearray(1024)
    for p in range(1024):
        v = bd[p]
        if v == 0 or ((v == 1 or v == 2) and p in free) or (v == 1 and p not in claimed):
            wk[p] = 1
    INF = 10 ** 6
    dist = [INF] * 4096
    par = [-1] * 4096
    pact = [0] * 4096
    s0 = pos * 4 + face
    dist[s0] = 0
    heap = [(0, s0)]
    push, pop = heapq.heappush, heapq.heappop
    while heap:
        d, s = pop(heap)
        if d > dist[s]:
            continue
        p = s >> 2
        f = s & 3
        q = N1[f][p]
        if wk[q]:
            ns = q * 4 + f
            if d + 1 < dist[ns]:
                dist[ns] = d + 1
                par[ns] = s
                pact[ns] = A_FWD
                push(heap, (d + 1, ns))
        for a, nf in ((A_LEFT, (f - 1) & 3), (A_RIGHT, (f + 1) & 3)):
            q = N1[nf][p]
            if wk[q]:
                ns = q * 4 + nf
            elif bd[q] == 4:
                ns = p * 4 + nf
            else:
                continue
            if d + 2 < dist[ns]:
                dist[ns] = d + 2
                par[ns] = s
                pact[ns] = a
                push(heap, (d + 2, ns))
        q = N2[f][p]
        if wk[q]:
            ns = q * 4 + f
            if d + 2 < dist[ns]:
                dist[ns] = d + 2
                par[ns] = s
                pact[ns] = A_JUMP
                push(heap, (d + 2, ns))
    return dist, par, pact


def path_to(par, pact, s):
    acts = []
    while par[s] != -1:
        acts.append(pact[s])
        s = par[s]
    acts.reverse()
    return acts


def walk_actions(bd, pos, face, acts, free_owner, got):
    for a in acts:
        if a == A_JUMP:
            pos = N2[face][pos]
        else:
            if a == A_LEFT:
                face = (face - 1) & 3
            elif a == A_RIGHT:
                face = (face + 1) & 3
            q = N1[face][pos]
            if bd[q] == 4:
                continue
            pos = q
        v = bd[pos]
        if v == 2:
            bd[pos] = 3
            got.append((pos, 2))
        elif v == 1:
            bd[pos] = 0
            got.append((pos, 1))
        elif v != 0:
            return None
    return pos, face


class BeamNode:
    __slots__ = ('bd', 'pos', 'face', 't', 'done', 'rings', 'lost', 'parent', 'seg', 'f', 'end')

    def __init__(self, bd, pos, face, t, done, rings, lost, parent, seg):
        self.bd = bd
        self.pos = pos
        self.face = face
        self.t = t
        self.done = done
        self.rings = rings
        self.lost = lost
        self.parent = parent
        self.seg = seg
        self.f = 0
        self.end = False


def tile_distance_table(targets):
    n = len(targets)
    table = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            best = 99
            for (ax, ay) in targets[i].tiles:
                for (bx, by) in targets[j].tiles:
                    dx = abs(ax - bx)
                    dy = abs(ay - by)
                    d = min(dx, 32 - dx) + min(dy, 32 - dy)
                    if d < best:
                        best = d
            table[i][j] = table[j][i] = max(0, best - 1)
    return table


def segment_ok(child):
    global game_array, player_facing, time_taken, rings_left, jumping, ai_mode
    if time.time() > plan_deadline:
        raise PlanTimeout()
    parent = child.parent
    saved = save_state()
    stale = list(points_in_loop)
    pbd = parent.bd
    try:
        game_array = [[pbd[y * 32 + x] for x in range(32)] for y in range(32)]
        player_position[0], player_position[1] = parent.pos % 32, parent.pos // 32
        player_facing = facing(parent.face)
        ai_mode = True
        jumping = 0
        time_taken = 0
        rings_left = 100000
        del points_in_loop[:]
        perf = [False, False]
        for a in child.seg:
            if not execute(0, False, 0, perf, action(a)):
                return False
        bd = bytearray(1024)
        for y in range(32):
            row = game_array[y]
            for x in range(32):
                bd[y * 32 + x] = int(row[x])
        if player_position[1] % 32 * 32 + player_position[0] % 32 != child.pos or int(player_facing) != child.face:
            return False
        child.bd = bd
        return True
    except LoopBudget:
        return False
    except IndexError:
        return False
    finally:
        restore_state(saved)
        points_in_loop[:] = stale


def beam_plan(targets, width, per_target=3, must_first=frozenset()):
    n = len(targets)
    full = (1 << n) - 1
    bd0 = bytearray(1024)
    for y in range(32):
        for x in range(32):
            bd0[y * 32 + x] = int(game_array[y][x])
    tile_owner = {}
    claimed = {t[1] * 32 + t[0] for tg in targets for t in tg.tiles}
    for j, tg in enumerate(targets):
        if tg.free:
            tile_owner[tg.tiles[0][1] * 32 + tg.tiles[0][0]] = j
    table = tile_distance_table(targets)
    inner = [tg.min_cost for tg in targets]
    mst_cache = {}
    bit = [1 << j for j in range(n)]

    def remaining_list(done):
        return [j for j in range(n) if not done & bit[j]]

    def heuristic(done):
        h = mst_cache.get(done)
        if h is not None:
            return h
        rem = remaining_list(done)
        h = sum(inner[j] for j in rem)
        if len(rem) > 1:
            intree = {rem[0]}
            best = {j: table[rem[0]][j] for j in rem[1:]}
            while best:
                j = min(best, key=best.get)
                h += best.pop(j)
                for k in best:
                    if table[j][k] < best[k]:
                        best[k] = table[j][k]
        blue_rem = [j for j in rem if targets[j].has_blue]
        loss = min((targets[j].tail_loss for j in blue_rem), default=0)
        h += LOSS_PENALTY * loss
        mst_cache[done] = h
        return h

    pos0 = player_position[1] % 32 * 32 + player_position[0] % 32
    root = BeamNode(bd0, pos0, int(player_facing), 0, 0, 0, 0, None, [])
    for j, tg in enumerate(targets):
        if not tg.recipes and not tg.free:
            root.done |= bit[j]
    root.f = heuristic(root.done)
    layer = [root]
    finals = []
    stuck = []
    risky = set()
    for depth in range(n + 4):
        if not layer:
            break
        children = {}
        for node in layer:
            if node.done == full or node.bd.count(2) == 0:
                finals.append(node)
                continue
            free = {p for p, j in tile_owner.items() if not node.done & bit[j] and node.bd[p] in (1, 2)}
            dist, par, pact = travel_search(node.bd, node.pos, node.face, free, claimed)
            cands = []
            pending_first = any(not node.done & bit[j] for j in must_first)
            for j in remaining_list(node.done):
                tg = targets[j]
                if pending_first and j not in must_first:
                    continue
                if tg.free and node.bd[tg.tiles[0][1] * 32 + tg.tiles[0][0]] not in (1, 2):
                    continue
                if tg.free and not tg.recipes:
                    p0 = tg.tiles[0][1] * 32 + tg.tiles[0][0]
                    s0 = min(range(p0 * 4, p0 * 4 + 4), key=lambda s: dist[s])
                    if dist[s0] < 10 ** 6:
                        cands.append((node.t + dist[s0] + heuristic(node.done | bit[j]), j, (dist[s0], (dist[s0], s0, None), None, None)))
                    continue
                per = []
                for entry, opts in tg.arrivals.items():
                    best = None
                    for (st, add, act) in opts:
                        d = dist[st]
                        if d < 10 ** 6 and (best is None or d + add < best[0]):
                            best = (d + add, st, act)
                    if best is None:
                        continue
                    for r in tg.recipes[entry]:
                        per.append((best[0] + r.cost, best, entry, r))
                per.sort(key=lambda c: c[0])
                seen_exit = set()
                taken = 0
                for c in per:
                    ek = (c[2], c[3].exit)
                    if c[3].exit in seen_exit:
                        continue
                    seen_exit.add(c[3].exit)
                    cands.append((node.t + c[0] + heuristic(node.done | bit[j]), j, c))
                    taken += 1
                    if taken >= per_target:
                        break
            cands.sort(key=lambda c: c[0])
            made = 0
            for (f_est, j, c) in cands:
                if made >= width:
                    break
                total, best, entry, r = c
                tg = targets[j]
                st = best[1]
                acts = path_to(par, pact, st)
                bd = bytearray(node.bd)
                got = []
                res = walk_actions(bd, node.pos, node.face, acts, tile_owner, got)
                if res is None:
                    continue
                done = node.done | bit[j]
                rings = node.rings
                bad = False
                for (p, v) in got:
                    jj = tile_owner.get(p)
                    if jj is None:
                        if v == 1 and p not in claimed:
                            rings += 1
                            continue
                        bad = True
                        break
                    done |= bit[jj]
                    if v == 1:
                        rings += 1
                if bad:
                    continue
                if r is None:
                    t = node.t + total
                    if bd.count(2) == 0:
                        lost = node.lost
                        for k in remaining_list(done):
                            lost += targets[k].ring_yield
                        child = BeamNode(bd, res[0], res[1], t, full, rings, lost, node, acts)
                        child.end = True
                        child.f = t + LOSS_PENALTY * lost
                        finals.append(child)
                        made += 1
                        continue
                    child = BeamNode(bd, res[0], res[1], t, done, rings, node.lost, node, acts)
                    child.f = t + heuristic(done)
                    key = (done, child.pos, child.face)
                    old = children.get(key)
                    if old is None or child.f < old.f:
                        children[key] = child
                    made += 1
                    continue
                if bd.count(2) == 0 and any(v == 2 for (p, v) in got):
                    continue
                seg = acts + [best[2]]
                t = node.t + best[0]
                for (tx, ty), v in r.final.items():
                    bd[ty * 32 + tx] = v
                ex, ey, ef = r.exit
                if bd.count(2) == 0:
                    t += r.win_cost
                    rings += r.win_rings
                    lost = node.lost + (r.rings - r.win_rings)
                    for k in remaining_list(done):
                        lost += targets[k].ring_yield
                    child = BeamNode(bd, ey * 32 + ex, ef, t, full, rings, lost, node, seg + r.actions[:r.win_len])
                    child.end = True
                    child.f = t + LOSS_PENALTY * lost
                    finals.append(child)
                    made += 1
                    continue
                else:
                    t += r.cost
                    rings += r.rings
                    child = BeamNode(bd, ey * 32 + ex, ef, t, done, rings, node.lost, node, seg + r.actions)
                    child.f = t + heuristic(done)
                    key = (done, child.pos, child.face)
                old = children.get(key)
                if old is None or child.f < old.f:
                    children[key] = child
                made += 1
        layer = []
        for c in sorted(children.values(), key=lambda c: c.f):
            if len(layer) >= width:
                break
            if segment_ok(c):
                layer.append(c)
            else:
                gone = c.done & ~c.parent.done
                for j in range(n):
                    if gone & bit[j] and targets[j].free and targets[j].has_blue:
                        risky.add(j)
        if not layer and not finals:
            break
    BEAM_STATS["risky"] = frozenset(risky)
    return finals, root




def node_actions(node):
    segs = []
    while node is not None:
        segs.append(node.seg)
        node = node.parent
    out = []
    for s in reversed(segs):
        out.extend(s)
    return out


def run_plan(actions, visuals=False):
    global game_array, player_facing, time_taken, rings_left, jumping, ai_mode
    saved = save_state()
    stale = list(points_in_loop)
    try:
        game_array = copy.deepcopy(game_array)
        ai_mode = True
        jumping = 0
        time_taken = 0
        del points_in_loop[:]
        perf = [False, False]
        steps = 0
        for a in actions:
            ok = execute(0, False, 0, perf, action(a))
            steps += 1
            if not ok:
                break
        return perf[1], time_taken, rings_left, steps
    except IndexError:
        return False, time_taken, rings_left, -1
    finally:
        restore_state(saved)
        points_in_loop[:] = stale


def verify_finals(finals, verbose=False):
    finals.sort(key=lambda c: (c.lost, c.t))
    for c in finals:
        acts = node_actions(c)
        done, tt, rl, steps = run_plan(acts)
        if verbose:
            print("candidate", c.t, c.lost, "->", done, tt, rl)
        if done:
            return (acts, tt, rl)
    return None


def plan_level(width=None, verbose=False):
    saved_guard = install_loop_guard()
    try:
        return plan_level_guarded(width, verbose)
    finally:
        remove_loop_guard(saved_guard)


def plan_level_guarded(width=None, verbose=False):
    global plan_deadline
    width = width or AI_BEAM_WIDTH
    detect_clusters()
    targets = build_targets()
    t0 = time.time()
    for tg in targets:
        compute_recipes(tg)
    for tg in list(targets):
        if len(tg.tiles) > 1 and not tg.recipes:
            targets.remove(tg)
            for t in tg.tiles:
                one = Target([t], [], True, tg.cluster)
                one.has_blue = game_array[t[1]][t[0]] == spheres.BLUE
                compute_recipes(one)
                targets.append(one)
    for cl in cluster_array.contents:
        solved = [t for t in getattr(cl, 'targets', []) if t.recipes]
        if solved:
            cl.opt_trav = sum(t.min_cost for t in solved)
    t1 = time.time()
    best = None
    plan_deadline = time.time() + AI_TIME_LIMIT
    try:
        for budget in LOOP_BUDGETS:
            set_loop_budget(budget)
            finals, root = beam_plan(targets, width)
            best = verify_finals(finals, verbose)
            if best is None and BEAM_STATS.get("risky"):
                finals, root = beam_plan(targets, width, must_first=BEAM_STATS["risky"])
                best = verify_finals(finals, verbose)
            if best is not None:
                break
    except PlanTimeout:
        finals = []
    t2 = time.time()
    info = {"recipe_time": t1 - t0, "beam_time": t2 - t1, "targets": len(targets), "finals": len(finals)}
    return best, info


def start_ai():
    global ai_mode, ai_plan, ai_index
    ai_mode = True
    best, info = plan_level()
    if best is None:
        ai_mode = False
        print("AI could not find a complete plan")
        return False
    ai_plan, ai_index = best[0], 0
    print(f"AI plan: {len(ai_plan)} moves, predicted time {best[1]}, rings left {best[2]}")
    return True


def next_ai_action():
    global ai_index
    if ai_index >= len(ai_plan):
        return action.NOTHING
    act = action(ai_plan[ai_index])
    ai_index += 1
    return act


def run_ai(wait_time, use_visuals, perfect_rings, perf_comp):
    delay = wait_time if wait_time else (AI_STEP_DELAY if use_visuals else 0)
    while ai_index < len(ai_plan):
        if not execute(delay, use_visuals, perfect_rings, perf_comp, next_ai_action()):
            break


def new_level():
    global game_array, game_array_start, player_start, player_facing, time_taken, ai_mode, jumping, ai_plan, ai_index
    game_array_start = setupArray(True)
    game_array = copy.deepcopy(game_array_start)
    player_start = [player_position[0], player_position[1]]
    player_facing = facing.UP
    time_taken = 0
    jumping = 0
    ai_mode = False
    ai_plan, ai_index = [], 0
    points_in_loop[:] = []
    cluster_array.contents[:] = []
    cluster_array.total_tiles[:] = []


def benchmark(levels=20, seed=1, width=None):
    global TEST_CHUNKS
    TEST_CHUNKS = None
    random.seed(seed)
    rows = []
    for i in range(levels):
        new_level()
        while game_array[player_position[1] % 32][player_position[0] % 32] != spheres.EMPTY:
            new_level()
        total_rings = rings_left
        t0 = time.time()
        best, info = plan_level(width)
        plan_seconds = time.time() - t0
        if best is None:
            rows.append((False, False, 0, plan_seconds))
            print(f"level {i + 1}: no complete plan ({plan_seconds:.1f}s)")
        else:
            perfect = best[2] <= 0
            rows.append((True, perfect, best[1], plan_seconds))
            print(f"level {i + 1}: time {best[1]}, rings {total_rings - best[2]}/{total_rings}, plan {plan_seconds:.1f}s")
    done = [r for r in rows if r[0]]
    print(f"completed {len(done)}/{levels}, perfect {sum(r[1] for r in rows)}/{levels}")
    if done:
        print(f"mean time {sum(r[2] for r in done) / len(done):.1f}, mean planning {sum(r[3] for r in rows) / len(rows):.1f}s")


def execute(wait_time, use_visuals, perfect_rings, perf_comp, ref_action= action.NOTHING):
    global game_array, player_facing, jumping, time_taken

    # print frame to console
    x = 0
    y = 0
    for i in game_array:
        if use_visuals:
            for j in i:
                if x == player_position[0] and y == player_position[1]:
                    match player_facing:
                        case facing.UP:
                            print(f"{LBLUE}^", end=" ")
                        case facing.DOWN:
                            print(f"{LBLUE}v", end=" ")
                        case facing.RIGHT:
                            print(f"{LBLUE}>", end=" ")
                        case facing.LEFT:
                            print(f"{LBLUE}<", end=" ")
                        case _:
                            pass

                elif j == 3:
                    print(f"{RED}O", end=" ")
                elif j == 2:
                    print(f"{BLUE}O", end=" ")
                elif j == 1:
                    print(f"{YELLOW}o", end=" ")
                elif j == 4:
                    print(f"{WHITE}X", end=" ")

                else:
                    print(f" ", end=" ")
                x += 1
            y += 1
            x = 0

            print("")

    if jumping > 0:
        moveForward()
        jumping -= 1
        if jumping != 0:
            return True
    else:
        if not ai_mode: ref_action = decideAction()
        match ref_action:
            case action.NOTHING:
                time_taken += 1
            case action.TURNLEFT:
                player_facing -= 1

                if player_facing < 0:
                    player_facing += 4
                time_taken += 2
            case action.TURNRIGHT:
                player_facing += 1
                player_facing %= 4
                time_taken += 2
            case action.JUMP:
                time_taken += 2
                moveForward()

        moveForward()
    # move player based on what was decided/force movement for jumping
    currentpos = player_position
    state_bool = resolveCurrentSpace(currentpos)

    if countSpheresRemaining() == 0:
        perf_comp[1] = True
        return False
    # check for spheres that need to turn into rings
    # check for victory (0 blue remaining)

    # process visuals if needed
    # vsync/wait
    if wait_time: time.sleep(wait_time)
    return state_bool




def main_setup(wait_time, use_visuals, perfect_rings):
    global ai_mode
    perf_comp = [False, False]

    go = True
    while go and not ai_mode:
        go = execute(wait_time, use_visuals, perfect_rings, perf_comp)

    if ai_mode:
        run_ai(wait_time, use_visuals, perfect_rings, perf_comp)


    if rings_left == 0:
        perf_comp[0] = True
    return time_taken, perf_comp[0], perf_comp[1]

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    rings_left = 0

    player_facing = facing.UP
    points_in_loop = []
    WHITE = "\033[37m"
    RED = "\033[31m"
    LBLUE= "\033[94m"
    BLUE = "\033[1;34m"

    YELLOW = "\033[33m"
    if len(sys.argv) > 1 and sys.argv[1] == "bench":
        benchmark(int(sys.argv[2]) if len(sys.argv) > 2 else 20, int(sys.argv[3]) if len(sys.argv) > 3 else 1)
        sys.exit()
    game_array_start = setupArray(True)
    game_array = copy.deepcopy(game_array_start)
    player_start = [player_position[0], player_position[1]]
    result = main_setup(0,True,12)
    print(f"\033[97mTIME: {result[0]} PERFECT RINGS: {result[1]} COMPLETED: {result[2]}")
    print("\033[97mACTIONS:", "".join(ACT_CHARS[a] for a in ai_plan))
# This is a sample Python script.
import copy
import random
import time
from enum import IntEnum
from pydoc import resolve

from levelchunks import levelchunks
from levelchunks import ring_amounts
# Press Shift+F10 to execute it or replace it with your code.
# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.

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
    ALTERNATING = 4
    S = 5

player_position = [15, 17]
ai_mode = False
decision_array = []

class ClusterArray:
    def __init__(self, contents, size, total_tiles):
        self.contents = contents
        self.size = size
        self.total_tiles = total_tiles

cluster_array = ClusterArray([], 0, [])

class Cluster:
    def __init__(self, contents, size, cluster_type):
        self.contents = contents
        self.size = size
        self.cluster_type = cluster_type

        # [[least x, least y], [greatest x, least y], [least x, greatest y], [greatest x, greatest y]]
        self.corners = [[contents[0][0], contents[0][1]], [contents[0][0], contents[0][1]],
                        [contents[0][0], contents[0][1]], [contents[0][0], contents[0][1]]]
        self.br = [spheres.BLUE, spheres.RING]


        self.checkType(contents[0][0], contents[0][1])

        if self.cluster_type != ClusterType.INDIVIDUAL: self.resolveCluster(contents[0][0], contents[0][1])

        if self.cluster_type == ClusterType.RINGABLE:
            self.ring_corner()

        cluster_array.contents.append(self)
        
    def checkType(self, x, y):
        any_one_adj, one_adj, two_adj = False, False, False
        #replace game array with vars

        x1i, x2i, = game_array[y][(x + 1) % 32], game_array[y][(x + 2) % 32]
        x1d, x2d, = game_array[y][(x - 1) % 32], game_array[y][(x - 2) % 32]
        y1i, y2i = game_array[(y + 1) % 32][x], game_array[(y + 2) % 32][x]
        y1d, y2d = game_array[(y - 1) % 32][x], game_array[(y - 2) % 32][x]
        xy11i, xy22i = game_array[(y + 1) % 32][(x + 1) % 32], game_array[(y + 2) % 32][(x + 2) % 32]
        xy12i, xy21i = game_array[(y + 2) % 32][(x + 1) % 32], game_array[(y + 1) % 32][(x + 2) % 32]
        xy11d, xy22d = game_array[(y - 1) % 32][(x - 1) % 32], game_array[(y - 2) % 32][(x - 2) % 32]
        xy12d, xy21d = game_array[(y - 2) % 32][(x - 1) % 32], game_array[(y - 1) % 32][(x - 2) % 32]

        #checks for ringable_red clusters
        adj_list = [x1i, x1d, y1i, y1d]
        if any(i == spheres.RED for i in adj_list) and any(j == spheres.BLUE for j in adj_list):
            self.cluster_type = ClusterType.RINGABLE_RED
            return

        # if x1i in self.br or y1i in self.br or xy11i in self.br:
        #     any_one_adj = True
        #
        # if x2i in self.br and y2i in self.br and xy22i in self.br:
        #     two_adj = True

        adj_list = [x1i, y1i, x2i, y2i]
        if not any (i in self.br for i in adj_list):
            self.cluster_type = ClusterType.INDIVIDUAL
            return

        # if x1i in self.br and y1i in self.br and xy11i in self.br:
        #     one_adj = True
        # elif any_one_adj and not two_adj:
        #     self.cluster_type = ClusterType.SMALL
        #     return
            
        if two_adj and not one_adj:
            self.cluster_type = ClusterType.ALTERNATING

        #checks for ringable clusters and remaining ringable_red clusters
        adj_list = [x1i, y1i, xy11i, xy21i, xy12i, xy22i]
        if all(i in [spheres.BLUE, spheres.RED] for i in adj_list):
            if any(j == spheres.RED for j in adj_list):
                self.cluster_type = ClusterType.RINGABLE_RED
            else:
                self.cluster_type = ClusterType.RINGABLE

        if one_adj and two_adj and xy21i and xy12i in self.br:
            if self.br == [spheres.BLUE]:
                self.cluster_type = ClusterType.RINGABLE
            else:
                self.br = [spheres.BLUE]
                self.checkType(x, y)

        else: self.cluster_type = ClusterType.SMALL

    def resolveCluster(self, x, y):
        cluster_array.size += 1
        cluster_array.total_tiles.append([x, y])
        inc = 1
        # #Alternating checks every other square
        # if self.cluster_type == ClusterType.ALTERNATING: inc = 2
        # updates corners
        if x > self.corners[1][0]:
            self.corners[1] = [x, y]
        if y < self.corners[2][1]:
            self.corners[2] = [x, y]
        elif y > self.corners[3][1]:
            self.corners[3] = [x, y]

        #adds cardinally adjacent blue spheres and rings to cluster
        if [(x + inc) % 32, y] not in self.contents and game_array[y][(x + inc) % 32] in self.br:
            self.contents.append([(x + inc) % 32, y])
            self.resolveCluster((x + inc) % 32, y)
        if [x, (y + inc) % 32] not in self.contents and game_array[(y + inc) % 32][x] in self.br:
            self.contents.append([x, (y + inc) % 32])
            self.resolveCluster(x, (y + inc) % 32)
        if [(x - inc) % 32, y] not in self.contents and game_array[y][(x - inc) % 32] in self.br:
            self.contents.append([(x - inc) % 32, y])
            self.resolveCluster((x - inc) % 32, y)
        if [x, (y - inc) % 32] not in self.contents and game_array[(y - inc) % 32][x] in self.br:
            self.contents.append([x, (y - inc) % 32])
            self.resolveCluster(x, (y - inc) % 32)

    def ring_corner(self):
        inc = 1 #2
        while [(self.corners[0][0] + inc) % 32, self.corners[0][1]] in self.contents:
            inc += 1
        self.corners[1] = [(self.corners[0][0] + inc - 1) % 32, self.corners[0][1]]
        self.size[0] = inc - 1

        inc = 1 #2
        while [self.corners[0][0], (self.corners[0][1] + inc) % 32] in self.contents:
            inc += 1
        self.corners[2] = [self.corners[0][0], (self.corners[0][1] + inc - 1) % 32]
        self.size[1] = inc - 1

        self.corners[3] = [(self.corners[0][0] + self.size[0]) % 32, (self.corners[0][1] + self.size[1]) % 32]

            
    # def best_case_time(self):
    #     cost = 0
    #     if self.cluster_type == ClusterType.INDIVIDUAL: return 1
    #
    #     elif self.cluster_type == ClusterType.RINGABLE:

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

    #ENSURE IT'S NOT IMPOSSIBLE?
    global player_position
    if randomize_level:
        rings_left = 0
        r1 = random.randint(0,len(levelchunks)-1) #TEST_1
        # r1 = 3
        rings_left += ring_amounts[r1]
        for i in range(0,16):
            for j in range(0,16):
                game_array_l[i][j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    player_position = [j,i]
                    game_array_l[i][j] = 0

        r1 = random.randint(0,len(levelchunks)-1) #TEST_1
        # r1 = 3
        rings_left += ring_amounts[r1]
        for i in reversed(range(0,16)):
            for j in range(0,16):
                game_array_l[31-i][j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    game_array_l[31-i][j] = 0


        r1 = random.randint(0,len(levelchunks)-1) #TEST_1
        # r1 = 3
        rings_left += ring_amounts[r1]
        for i in range(0,16):
            for j in reversed(range(0,16)):
                game_array_l[i][31-j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    game_array_l[i][31-j] = 0
        r1 = random.randint(0,len(levelchunks)-1)
        rings_left += ring_amounts[r1]
        for i in reversed(range(0,16)):
            for j in reversed(range(0,16)):
                game_array_l[31-i][31-j] = levelchunks[r1][i][j]
                if levelchunks[r1][i][j] == 9:
                    game_array_l[31-i][31-j] = 0


    # TODO ring calculation

    # Use a breakpoint in the code line below to debug your script.
    # make a 32x32 array, fill it with points
    # precalculate amount of rings needed for a perfect or just set it
    return game_array_l

def resolveCurrentSpace(affected_space):
    global game_array
    global rings_left
    global jumping
    xg = affected_space[0]
    yg = affected_space[1]
    if game_array[yg][xg] == spheres.RED:
        print("Touched a red sphere (dont do that)")
        quit()
    #print(f"current space {xg} {yg} {game_array[yg][xg]}")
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

def countSpheresRemaining():
    global game_array
    remaining = 0
    for i in game_array:
        for j in i:
            if j == spheres.BLUE or j == 2:
                remaining += 1
    return remaining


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
    else:#TODO use invertx/inverty to change location of sphere check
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

    #if the difference is more than 16,check opposite side for a blue sphere
    #look towards center to start flood filling blue spheres with rings
    #if we dont find one at EVERY corner, dont fill rings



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



def recursiveRingCheck(starting_space,current_space,last_action,last_direction):
    starting_space[0] %= 32
    starting_space[1] %= 32
    if current_space == starting_space:
        spheresToRings(points_in_loop)
    if game_array[current_space[1]][current_space[0]] != spheres.RED:
        return
    if current_space in points_in_loop:
        #print(f"point already in loop {current_space}")
        return
    #print(f"new point: {current_space}")
    points_in_loop.append(current_space)
    # check direction
    if last_direction == facing.UP:

        if game_array[current_space[1]-1][current_space[0]] == 3:
            start_copy = copy.deepcopy(current_space)
            start_copy[1] -=1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.UP)

        if game_array[current_space[1]][current_space[0]-1] == 3:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.LEFT)

        if game_array[current_space[1]][current_space[0]+1] == 3:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.RIGHT)

    if last_direction == facing.DOWN:
        if game_array[current_space[1]+1][current_space[0]] == spheres.RED:
            start_copy = copy.deepcopy(current_space)
            start_copy[1] += 1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.DOWN)

        if game_array[current_space[1]][current_space[0]-1] == spheres.RED:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.LEFT)

        if game_array[current_space[1]][current_space[0]+1] == spheres.RED:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[0] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.RIGHT)

    if last_direction == facing.LEFT:
        if game_array[current_space[1]][current_space[0]-1] == spheres.RED:
            start_copy = copy.deepcopy(current_space)
            start_copy[0] -= 1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.LEFT)

        if game_array[current_space[1]+1][current_space[0]] == spheres.RED:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.DOWN)

        if game_array[current_space[1]-1][current_space[0]] == spheres.RED:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.UP)


    if last_direction == facing.RIGHT:
        if game_array[current_space[1]][current_space[0]+1] == spheres.RED:
            start_copy = copy.deepcopy(current_space)
            start_copy[0] += 1
            recursiveRingCheck(starting_space, start_copy, action.NOTHING, facing.RIGHT)

        if game_array[current_space[1]+1][current_space[0]] == spheres.RED:
            if last_action != action.TURNRIGHT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] += 1
                recursiveRingCheck(starting_space, start_copy, action.TURNRIGHT, facing.DOWN)


        if game_array[current_space[1]-1][current_space[0]] == spheres.RED:
            if last_action != action.TURNLEFT:
                start_copy = copy.deepcopy(current_space)
                start_copy[1] -= 1
                recursiveRingCheck(starting_space, start_copy, action.TURNLEFT, facing.UP)

    points_in_loop.pop()
    #print(f"removed point {current_space}")




def moveForward():
    global player_facing
    #global player_position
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

def decideAction(time_taken):
    global ai_mode
    print(decision_array)
    decision = input(f"\033[0mSPHERES:{countSpheresRemaining()} RINGS:{rings_left} TIME: {time_taken} INPUT:")
    decision_array.append(decision)

    if ai_mode:
        time.sleep(0.5)
    else:
        #decision = input(f"\033[0mSPHERES:{countSpheresRemaining()} RINGS:{rings_left} INPUT:")
        if "ai" in decision:
            ai_mode = True

            #find clusters of blue spheres and rings
            for y in range(32):
                for x in range(32):
                    if game_array[y][x] == spheres.BLUE or game_array[y][x] == spheres.RING:
                        #if already in a cluster, move on
                        if [x, y] not in cluster_array.total_tiles:
                            cluster = Cluster([[x, y]], [1, 1], ClusterType.INDIVIDUAL)


            # Print clusters with unique colors and designated corners
            debug_array = copy.deepcopy(game_array)

            cluster_colors = [
                "\033[1;31m",  # Red
                "\033[1;32m",  # Green
                "\033[1;33m",  # Yellow
                "\033[1;34m",  # Blue
                "\033[1;35m",  # Magenta
                "\033[1;36m",  # Cyan
                "\033[1;37m",  # White
                "\033[91m",    # Bright red
                "\033[92m",    # Bright green
                "\033[93m",    # Bright yellow
                "\033[94m",    # Bright blue
                "\033[95m",    # Bright magenta
                "\033[96m",    # Bright cyan
            ]

            RESET = "\033[0m"

            for i, cluster in enumerate(cluster_array.contents):
                color = cluster_colors[i % len(cluster_colors)]
                symbol = chr(65 + (i % 26))
                corner_symbol = symbol.lower()

                # Identify the four designated corners
                corners = cluster.corners

                for x, y in cluster.contents:
                    if game_array[y][x] not in cluster.br:
                        debug_array[y][x] = f"\033[1;31m&{RESET}"

                    elif [x, y] in corners:
                        debug_array[y][x] = f"{color}{corner_symbol}{RESET}"

                    else:
                        debug_array[y][x] = f"{color}{symbol}{RESET}"

            # Print the array
            for row in debug_array:
                for tile in row:
                    if isinstance(tile, str):
                        print(tile, end=" ")
                    elif tile == spheres.RED:
                        print(f"{RED}O{RESET}", end=" ")
                    elif tile == spheres.BLUE:
                        print(f"{BLUE}O{RESET}", end=" ")
                    elif tile == spheres.RING:
                        print(f"{YELLOW}o{RESET}", end=" ")
                    elif tile == spheres.BUMPER:
                        print(f"{WHITE}X{RESET}", end=" ")
                    else:
                        print(" ", end=" ")
                print()


            return decideAction(time_taken)


    if "l" in decision or "4" in decision:
        return action.TURNLEFT
    if "r" in decision or "6" in decision:
        return action.TURNRIGHT
    if "j" in decision:
        return action.JUMP
    return action.NOTHING
    #TODO add AI that makes the decision
    # game_array is a 2d list of spheres enums with the format [Y][X] (because i coded it wrong)
    # player_facing is an enum
    # time_taken is for scoring the AI
    # rings_left for perfects
    # player_position is [X,Y]

def mainLoop(wait_time, use_visuals, perfect_rings):
    #most inputs to this function are unused
    global game_array
    global player_facing
    #global player_position
    time_taken = 0 # turning + moving costs 2, going straight costs 1
    perfect = False
    completed = False
    jumping = 0

    #TEST_1
    # for i in range(11):
    #     moveForward()
    # player_facing = facing.LEFT
    # moveForward()

    # setup performance evaluators, ie steps moved/cost, ring/sphere amount
    while True:
        #print frame to console
        x = 0
        y = 0
        for i in game_array:
            for j in i:
                if x == player_position[0] and y == player_position[1]:
                    match player_facing:
                        #If output spacing undesired, just return " " to ""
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

        if jumping >0:
            moveForward()
            jumping -= 1
            if jumping != 0:
                continue
        else:# decide what to do based on current state (not my problem)
          match decideAction(time_taken):
            case action.NOTHING:
                moveForward()
                time_taken += 1
            case action.TURNLEFT:
                player_facing -= 1

                if player_facing <0:
                    player_facing+=4
                moveForward()
                time_taken += 2
            case action.TURNRIGHT:
                player_facing += 1
                player_facing %= 4
                moveForward()
                time_taken += 2
            case action.JUMP:
                time_taken += 2 #My jump fixes
                jumping = 1
                moveForward()
                continue
            case _:
                moveForward()
        # move player based on what was decided/force movement for jumping
        currentpos = player_position
        resolveCurrentSpace(currentpos)
        # check current map for things such as:
        # if not jumping:
        #   if on red, lose
        #   if on blue, turn it red
        #   if on ring, collect it
        #   bonus: if on yellow, set up jump x5
        #   if bumper, go back, im not implementing

        if countSpheresRemaining() == 0:
            completed = True
            break
        # check for spheres that need to turn into rings
        # check for victory (0 blue remaining)

        # process visuals if needed
        # vsync/wait
        time.sleep(wait_time)
    if rings_left == 0:
        perfect = True
    return time_taken,perfect,completed

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    global game_array
    rings_left = 0

    player_facing = facing.UP
    points_in_loop = []
    WHITE = "\033[37m"
    RED = "\033[31m"
    LBLUE= "\033[94m"
    BLUE = "\033[1;34m"

    YELLOW = "\033[33m"
    game_array = setupArray(True)
    mainLoop(0,True,12)

    #TODO cleanup or print more info here

# See PyCharm help at https://www.jetbrains.com/help/pycharm/

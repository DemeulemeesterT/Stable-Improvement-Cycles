from random import random
from copy import deepcopy


# The below codes are mostly identical to the code by Erdil & Ergin: https://doi.org/10.3886/E113247V1
# I only changed some Python notation to more up to date usage, and added some comments.
# The correction in their code is in the function improve_allocations(), where I added some lines to remove students from proposals (as discussed in the accompanying note)


def Ergin_Erdil_Alg(N, A, Q):
    # Careful, no control of random seed happens here.
    # I advice to use your own code to implement DA with tie-breaking,
        # and use the second part of this code to compute SICs.

    ## Ergin-Erdil Algorithm
    A_tb = TB(A, tie_break)
    rv = DA_Erdil_ergin(N, A_tb, Q)
    rv = SIC_EE(N, A, Q, rv['stable_all'], rv['proposeoffset'])
##    if rv['iterations'] > 0 :
##        print N
##        print A_tb
##        print Q
##        printS(N)
##        printS(A)
##        printS(A_tb)
##        printS(Q)
##        printS(rv['allocation'])
##        printS(rv['proposeoffset'])
    return rv['optimal_all'], rv['iterations'], rv['total_moves'], rv['total_cycles'], rv['improved_students']

############# TIE-BREAKING ############

def nonuniform_tie_break(A):
    # Multiple Tie-Breaking
        # Random draws for each school
    new_A = []
    for school in A:
        ranks = {}
        for key,value in list(school.items()):
            ranks[key] = value + random()
        new_A.append(ranks)
    return new_A        

def uniform_tie_break(A):
    # Single Tie-Breaking
        # One random draw for each student
    n = len(A[0])
    rv = []
    for student in range(n):
        rv.append(random())
    
    new_A = []
    for school in A:
        ranks = {}
        for key,value in list(school.items()):
            ranks[key] = value + rv[key]
        new_A.append(ranks)
    return new_A

tie_break = nonuniform_tie_break

def TB(A, tb_function):
    return tb_function(A)


############# DEFERRED ACCEPTANCE ###############

def DA_Erdil_ergin(N, A, Q, print_out = False):
    (all, pro_off) = gale_shapley_Erdil_Ergin(N, A, Q, print_out)
    return {'stable_all' : all, 'proposeoffset' : pro_off}

def gale_shapley_Erdil_Ergin(N, A, Q, print_out=False):
    """
        Returns object with two elements
            'stable_all': this is list with matching 
            'proposeoffset': contains the preferences of the objects to which the agents are assigned (indexed from 0)
    """
    kickedouts = list(range(len(N)))
    proposeoffset = [0] * len(N)
    allocation = []
    for school in A:
        allocation.append(set([]))

    while(True):
        if len(kickedouts) <= 0:
            break
        if print_out:
            print() 
            print(('allocation :', allocation))
            print(('kickedouts :', kickedouts))
            print(('pro_offset :', proposeoffset))
        new_kickedouts = []
        more_to_go = False
        for student in kickedouts:
            if proposeoffset[student] >= len(N[student]):
                new_kickedouts.append(student)
                proposeoffset[student] = len(N[student])
                continue

            more_to_go = True
            school_to_apply = N[student][proposeoffset[student]]
            if print_out:
                print((student, 'applies', school_to_apply))

            rank = A[school_to_apply].get(student, None)
            if rank is None:
                proposeoffset[student] += 1
                new_kickedouts.append(student)
                continue
            
            if len(allocation[school_to_apply]) < Q[school_to_apply] :
                allocation[school_to_apply].add(student)
                if print_out:
                    print(('student', student, 'assigned to', school_to_apply))
            else :
                std = list(allocation[school_to_apply])
                students_sorted_by_rank = list(zip([A[school_to_apply][el] for el in std], std))
                students_sorted_by_rank.sort()
                students_sorted_by_rank.reverse()
                students_sorted_by_rank = [el[1] for el in students_sorted_by_rank]
                
                assigned = False
##                for other_student in allocation[school_to_apply]:
                for other_student in students_sorted_by_rank:
                    if rank < A[school_to_apply][other_student]:
                        proposeoffset[other_student] += 1
                        new_kickedouts.append(other_student)
                        allocation[school_to_apply].add(student)
                        allocation[school_to_apply].remove(other_student)
                        assigned = True
                        if print_out:
                            print(('student', student, 'assigned to', school_to_apply))
                            print(('student', other_student, 'kicked out from', school_to_apply))
                        break
                if not assigned:
                    proposeoffset[student] += 1
                    new_kickedouts.append(student)
                    if print_out:
                        print(('student', student, 'rejected from', school_to_apply))

        kickedouts = new_kickedouts
        if not more_to_go :
            break
    return (allocation, proposeoffset)


########## STABLE IMPROVEMENT CYCLES ###########

def SIC_EE(N, A, Q, allocation, pro_off, print_out = False):
    """
        Careful: always imput all variables in the format of EE (if necessary, use transformation functions)

        This function finds stable improvement cycles

        N = preferences
        A = priorities
        Q = capacities
        allocation
        'pro_off' contains the preferences of the assigned objects for the agents

    """
    all = deepcopy(allocation)
    pro = construct_proposals(N, A, pro_off, print_out) # Dictionaries with for each school, the students who prefer that school to their current school, together with their rank.

    if print_out:
        print("Pro", pro)

    improved_students = set([])
    iterations = 0
    total_moves = 0
    total_cycles = 0
    
    while(True):
        if print_out:
            print(('allocation :', all))

        best = best_substitudes(pro) # Retain set of students with best rank among proposers, for each school
        graph, soe = construct_digraph(all, best) # Make graph with one node for each school
        
        obj = DFS(graph)
        if print_out:
            print(('pro_off    :', pro_off)) # Preferences of assigned students
            print(('application:', pro)) # Proposing students and their ranks at each school
            print(('best-subs  :', best)) # Set of students who propose with highest rank for each school (D_j in EE paper)
            print(('graph      :', graph))
            print(('soe        :', soe))
        obj.DFS() #Find cycle
        if print_out:
            print(('Cycle', obj.cycle))
        if obj.cycle is None:
            break
        improve_allocations(N, A, all, pro, soe, obj.cycle, print_out) # Careful, these variables are changed by this function
        if print_out:
            print(('pro_off after cycle:', pro_off)) # Preferences of assigned students
            print(('application after cycle:', pro))

        iterations += 1
        total_moves += calculate_moves(N, soe, obj.cycle)
        total_cycles += len(obj.cycle)
        for index in range(len(obj.cycle)-1):
            improved_students.add(soe[(obj.cycle[index], obj.cycle[index+1])])
        improved_students.add(soe[(obj.cycle[-1], obj.cycle[0])])

    return {'optimal_all' : all, 'iterations' : iterations, \
            'total_moves' : total_moves, 'total_cycles' : total_cycles , \
            'improved_students' : improved_students}


def SIC_EE_with_mistake_EE(N, A, Q, allocation, pro_off, print_out = False):
    """
        Careful: 
        This is the original implemetation by Erdil & Ergin, which contains a mistake in improve_allocations()
        N = preferences
        A = priorities
        Q = capacities
        allocation
        'pro_off' contains the preferences of the assigned objects for the agents

    """
    all = deepcopy(allocation)
    pro = construct_proposals(N, A, pro_off, print_out) # Dictionaries with for each school, the students who prefer that school to their current school, together with their rank.

    if print_out:
        print("Pro", pro)

    improved_students = set([])
    iterations = 0
    total_moves = 0
    total_cycles = 0
    
    while(True):
        if print_out:
            print(('allocation :', all))

        best = best_substitudes(pro) # Retain set of students with best rank among proposers, for each school
        graph, soe = construct_digraph(all, best) # Make graph with one node for each school
        
        
        obj = DFS(graph)
        if print_out:
            print(('pro_off    :', pro_off)) # Preferences of assigned students
            print(('application:', pro)) # Proposing students and their ranks at each school
            print(('best-subs  :', best)) # Set of students who propose with highest rank for each school (D_j in EE paper)
            print(('graph      :', graph))
            print(('soe        :', soe))
        obj.DFS() #Find cycle
        if print_out:
            print(('Cycle', obj.cycle))
        if obj.cycle is None:
            break
        improve_allocations_with_mistake_EE(N, A, all, pro, soe, obj.cycle, print_out) # Careful, these variables are changed by this function
        if print_out:
            print(('pro_off after cycle:', pro_off)) # Preferences of assigned students
            print(('application after cycle:', pro))

        iterations += 1
        total_moves += calculate_moves(N, soe, obj.cycle)
        total_cycles += len(obj.cycle)
        for index in range(len(obj.cycle)-1):
            improved_students.add(soe[(obj.cycle[index], obj.cycle[index+1])])
        improved_students.add(soe[(obj.cycle[-1], obj.cycle[0])])

    return {'optimal_all' : all, 'iterations' : iterations, \
            'total_moves' : total_moves, 'total_cycles' : total_cycles , \
            'improved_students' : improved_students}

def construct_proposals(N, A, proposeoffset, print_out = False):
    if print_out:
        print('\nconstruct_proposals()')
    proposals = []
    for school in range(len(A)):
        proposals.append({})
        
    for student in range(len(N)):
        for school_got_rejected in N[student][:proposeoffset[student]]:
            if print_out:
                print(('\tstudent', student, 'is rejected from', school_got_rejected,N[student][:proposeoffset[student]]))
            rank = A[school_got_rejected].get(student, None)
            if rank is None:
                continue
            students_in_the_same_rank = proposals[school_got_rejected].get(rank, None)
            if students_in_the_same_rank is None:
                students_in_the_same_rank = proposals[school_got_rejected][rank] = set([])
            students_in_the_same_rank.add(student)
    return proposals

def best_substitudes(proposals):
    bests = []
    for pro_school in proposals :
        ranks = list(pro_school.keys())
        if len(ranks) <= 0:
            bests.append(set([]))
            continue
        ranks.sort()
        bests.append(pro_school[ranks[0]]) # Add only students who are ranked highest and are proposing there
    return bests

def construct_digraph(from_set, to_set): # from_set = allocation, to_set is D_j, i.e., set of highest ranked proposing students at a school
    V = list(range(len(from_set)))
    
    graph = []
    for vertex in V:
        graph.append(set([]))
    students_on_the_edge = {}

    for v in V:
        fs = from_set[v] # fs is assigned students in school v
        for student in fs:
            for w in V :
                ts = to_set[w] # ts are students who are in highest ranked group among proposers at school w
                if student in ts:
                    graph[v].add(w) # edge between school v and w is there is a student assigned to v who is in D_w
                    students_on_the_edge[(v,w)] = student # with student 'student' preferring to be assigned to v instead of w
                    
    return graph, students_on_the_edge

class DFS:
    def __init__(self, G):
        self.G = G
        self.V = list(range(len(G)))
        self.cycle = None
        self.reset()

    def reset(self):
        # 0: white, 1:gray, 2:black
        self.color = [0] * len(self.V)
        self.pi = [None] * len(self.V)

    def DFS(self, print_out = False):
        if print_out:
            print('DFS()')
        for u in self.V:
            if (self.color[u] == 0) and (self.cycle is None):
                self.DFSVisit(u)

    def DFSVisit(self, u, print_out = False):
        self.color[u] = 1
        for v in self.G[u]:
            if self.cycle is not None:
                return
            if self.color[v] == 0:
                self.pi[v] = u
                self.DFSVisit(v)
            elif self.color[v] == 1:
                # there is a cycle
                path = [u]
                while (True):
##                    print path
                    if self.pi[path[-1]] is None:
                        raise RuntimeError(f"Parent is None while building cycle at node {path[-1]} — likely missing assignment in DFS")

                    path.append(self.pi[path[-1]])
                    if path[-1] == v:
                        path.reverse()
                        if print_out:
                            print(('found a cycle', path))
                        self.cycle = path
                        break
                    
        self.color[u] = 2


def improve_allocations(N, A, allocation, proposals, soe, cycle, print_out = False):
    if cycle is None or len(cycle) < 2 :
        return
    def move(school1, school2):
        student = soe[(school1, school2)]
        if print_out:
            print(('\tmove', school1, school2, 'student:', student))
        allocation[school1].remove(student)
        allocation[school2].add(student)
        rank = A[school2][student]
        #proposals[school2][rank].remove(student) # Removes student from their newly assigned school in proposals

        if len(proposals[school2][rank]) == 0:
            proposals[school2].pop(rank)

        ####### MODIFICATION IN CODE ERDIL & ERGIN ######
        # IMPORTANT: Also remove the student from all schools they wanted that are more preferred than their old school,
        # but less preferred than their new school

        pref_index_old_school = N[student].index(school1)
        pref_index_new_school = N[student].index(school2)

        #if print_out:
            #print('pref_index_old_school', pref_index_old_school)
            #print('pref_index_new_school', pref_index_new_school)

        for i in range(pref_index_new_school, pref_index_old_school):

            school3 = N[student][i]
            rank = A[school3][student]
            #if print_out:
            #    print("Rank student", student, "at school", school3, ":", rank)
            #    print("Proposals school", school3, ":", proposals[school3])
            #    print("Proposals school", school3, ":", proposals[school3][rank])
            #   print("student", student)
            #   print("Proposals", proposals)
                
            proposals[school3][rank].remove(student)

            if len(proposals[school3][rank]) == 0:
                proposals[school3].pop(rank)

        # END MODIFICATIONS
        ###################

        
        
    for index in range(len(cycle)-1):
        move(cycle[index], cycle[index+1])
    move(cycle[-1], cycle[0])


def improve_allocations_with_mistake_EE(N, A, allocation, proposals, soe, cycle, print_out = False):
    if cycle is None or len(cycle) < 2 :
        return
    def move(school1, school2):
        student = soe[(school1, school2)]
        if print_out:
            print(('\tmove', school1, school2, 'student:', student))
        allocation[school1].remove(student)
        allocation[school2].add(student)
        rank = A[school2][student]
        proposals[school2][rank].remove(student) # Removes student from their newly assigned school in proposals

        if len(proposals[school2][rank]) == 0:
            proposals[school2].pop(rank)        
        
    for index in range(len(cycle)-1):
        move(cycle[index], cycle[index+1])
    move(cycle[-1], cycle[0])

def calculate_moves(N, soe, cycle, print_out = False):
    if cycle is None or len(cycle) < 2 :
        return 0
    def move(school1, school2):
        student = soe[(school1, school2)]
        rv = N[student].index(school1) - N[student].index(school2)
        if print_out :
            print(('\tstudent', student, 'improved', rv, 'in his/her preference list'))
        return rv

    if print_out:
        print(('improvement cycle', cycle, 'details:'))
    moves = 0
    for index in range(len(cycle)-1):
        moves += move(cycle[index], cycle[index+1])
    moves += move(cycle[-1], cycle[0])
    return moves


def assignment_ranks(N, allocation):
    """
    Find rank of the assigned school for each student
    N: list of lists, N[i] = preference order of student i
    allocation: list of sets, allocation[j] = students assigned to school j
    
    Returns:
        ranks: list where ranks[i] is the rank of the assigned school for student i
               (0 = best, 1 = second best, etc.)
    """
    num_students = len(N)
    assigned_school = [None] * num_students

    # Invert the matching: student -> school
    for school, students in enumerate(allocation):
        for student in students:
            assigned_school[student] = school

    # Compute ranks
    ranks = []
    for student in range(num_students):
        school = assigned_school[student]
        rank = N[student].index(school)
        ranks.append(rank)

    return ranks

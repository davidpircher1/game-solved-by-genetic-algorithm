import random
from array import array
import matplotlib.pyplot as plt


def create_map():
    world = [
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 1, 0, 0, 0],  # 1 = poklad
        [0, 1, 0, 0, 0, 0, 0],
        [1, 0, 0, 0, 1, 0, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 2, 0, 0, 0]  # 2 = štart hráča
    ]
    return world


def parseInstruction(instruction):
    if instruction > 255:
        print("Invalid instruction")
    code = instruction >> 6  # prvé 2 bity
    address = instruction & 0b00111111  # posledných 6 bitov
    return code, address


def increment(memory, address_arg):
    memory[address_arg] = (memory[address_arg] + 1) % 256
    return memory


def decrement(memory, address_arg):
    memory[address_arg] = (memory[address_arg] - 1) % 256
    return memory


def jump(address_arg):
    return address_arg


def vypis(memory, address_arg):
    selection = memory[address_arg] & 0b11  # posledné 2 bity
    if selection == 0:
        return 'H'
    elif selection == 1:
        return 'D'
    elif selection == 2:
        return 'P'
    elif selection == 3:
        return 'L'
    return None


def calc_fitness(collected, steps):
    fitness = collected + (500 - steps) / 500  # mierne zvýhodní rýchlejšie riešenia
    return fitness


def evaluate(memory):
    # pamat stroja uz dostaneme ako argument
    PC = 0  # program counter
    steps = 0  # kroky instrukcii max 500
    treasureCounter = 5  # pocet pokladov

    # start hraca
    world = create_map()
    player_x, player_y = 3, 6

    # -------- hlavná slučka ---------
    playerMove = None
    collected = 0  # počet nájdených pokladov

    while steps < 500 and PC < 64:
        code, address = parseInstruction(memory[PC])
        # výber inštrukcie
        match code:
            case 0:
                memory = increment(memory, address)
            case 1:
                memory = decrement(memory, address)
            case 2:
                PC = jump(address)
                steps += 1
                continue
            case 3:
                playerMove = vypis(memory, address)

        # pohyb hraca
        if playerMove is not None:
            if playerMove == 'H':
                player_y -= 1
            elif playerMove == 'D':
                player_y += 1
            elif playerMove == 'P':
                player_x += 1
            elif playerMove == 'L':
                player_x -= 1

            # ošetrenie prechodu cez okraj
            if (player_x > 6 or player_x < 0) or (player_y > 6 or player_y < 0):
                fitness = calc_fitness(collected, steps)
                return fitness

            # kontrola pokladu
            if world[player_y][player_x] == 1:
                collected += 1
                world[player_y][player_x] = 0
                treasureCounter -= 1
                if treasureCounter == 0:
                    fitness = calc_fitness(collected, steps)
                    fitness = fitness + 10
                    return fitness

            playerMove = None

        steps += 1
        PC += 1

    # -------- výpočet fitness --------
    # jednoduchý príklad: viac pokladov = lepší výsledok
    fitness = calc_fitness(collected, steps)
    return fitness


# ------- Generovanie náhodného jedinca -------
def create_individual():
    # Vytvorenie prázdnej pamäte
    memory = array('B', [0] * 64)

    # Naplnenie náhodnými inštrukciami
    for i in range(64):
        opcode = random.randint(0, 3)  # 0=increment, 1=decrement, 2=jump, 3=vypis
        address = random.randint(0, 63)  # 6-bitová adresa
        memory[i] = (opcode << 6) | address

    return memory  # toto je náš jedinec


# ------ Generovanie populacie --------
def create_population(size):
    population = []  # vytvor prázdny zoznam
    for _ in range(size):  # opakuj size krát
        individual = create_individual()  # vytvor nového jedinca
        population.append(individual)  # pridaj ho do zoznamu
    return population  # vráť celú populáciu

#krizenie
def crossover(parent1, parent2):
    # bod kríženia - nahodne cislo
    point = random.randint(1, 63)

    # spojíme prvú časť z parent1 a druhú časť z parent2
    child = array('B', parent1[:point] + parent2[point:])

    return child

#mutacia
def mutate(child, mutation_rate):  # mutation_rate pravdepodobnost mutacie
    for i in range(len(child)):
        if random.random() < mutation_rate:
            opcode = random.randint(0, 3)
            address = random.randint(0, 63)
            child[i] = (opcode << 6) | address
    return child


# pomocna funkcia na vyhodnotenie populacie
def evaluate_population(population):
    pop_with_fitness = []
    for ind in population:
        ind_copy = ind[:]  # kopia pre bezpecne vyhodnotenie
        fit = evaluate(ind_copy)
        pop_with_fitness.append((fit, ind))

    # zoradenie pdola fitness
    pop_with_fitness.sort(key=lambda x: x[0], reverse=True)
    return pop_with_fitness


# turnajovy vyber
def tournament_selection(population_with_fitness, k=3):

    # Náhodne vyberieme k súperov do turnaja
    tournament_contenders = random.sample(population_with_fitness, k)

    # Z tejto malej skupiny vyberieme víťaza (toho s najvyššou fitness)
    winner = max(tournament_contenders, key=lambda x: x[0])

    # Vrátime víťazného jedinca
    return winner[1]

def roulette_selection(population_with_fitness):
    total_fitness = sum(f for f, _ in population_with_fitness)
    if total_fitness == 0:
        # všetci majú fitness = 0, vrátime náhodného jedinca
        return random.choice(population_with_fitness)[1]

    # náhodná hodnota z intervalu [0, total_fitness)
    pick = random.uniform(0, total_fitness)

    cumulative = 0
    for fitness, individual in population_with_fitness:
        cumulative += fitness
        if cumulative >= pick:
            return individual  # <-- vrátime iba jedinca, nie pár

    # fallback (zaokrúhľovacie chyby)
    return population_with_fitness[-1][1]


# check na poklady, ci ich najdu instrukcie spravne
def check(memory):
    # pamat stroja uz dostaneme ako argument
    PC = 0  # program counter
    steps = 0  # kroky instrukcii max 500
    treasureCounter = 5  # pocet pokladov

    # start hraca
    world = create_map()
    player_x, player_y = 3, 6

    # -------- hlavná slučka ---------
    playerMove = None
    collected = 0  # počet nájdených pokladov

    while steps < 500 and PC < 64:
        code, address = parseInstruction(memory[PC])
        # výber inštrukcie
        match code:
            case 0:
                memory = increment(memory, address)
            case 1:
                memory = decrement(memory, address)
            case 2:
                PC = jump(address)
                steps += 1
                continue
            case 3:
                playerMove = vypis(memory, address)

        # pohyb hraca
        if playerMove is not None:
            if playerMove == 'H':
                player_y -= 1
            elif playerMove == 'D':
                player_y += 1
            elif playerMove == 'P':
                player_x += 1
            elif playerMove == 'L':
                player_x -= 1

            print(f"Hrac ma suradnice X: {player_x}, Y: {player_y}")

            # ošetrenie prechodu cez okraj
            if (player_x > 6 or player_x < 0) or (player_y > 6 or player_y < 0):
                print("hrac vybocil z mapy", player_x, player_y)
                return 0

            # kontrola pokladu
            if world[player_y][player_x] == 1:
                print("Poklad najdeny X: ", player_x, " Y: ", player_y)
                collected += 1
                world[player_y][player_x] = 0
                treasureCounter -= 1
                if treasureCounter == 0:
                    print("Všetky poklady najdene")
                    return 0

            playerMove = None

        steps += 1
        PC += 1

# --- Konfigurácia algoritmu ---
population_size = int(input("Zadajte velkost populacie: "))
max_generations = int(input("Zadajte maximalny pocet generácii: "))
elitism_count = int(input("Zadajte pocet elitnych jedincov: "))
mutation_rate = float(input("Zadajte mieru mutacie (napr. 0.1 pre 10%): "))
typeof_selection = input("Zadajte selection ruleta/turnaj: ")
find_better = int(input("Zadajte pocet generacii na zlepsenie: "))



# --- Inicializácia ---
population = create_population(population_size)
generation = 0

# Zoznam na ukladanie top fitness hodnôt
top_fitness_history = []

# --- Hlavna slucka s evoluciou a fixnym poctom generacii po najdeni pokladov ---
best_overall = None
best_overall_fitness = 0.0
found_all_treasures = False
extra_generations = 0

while generation < max_generations:
    pop_with_fitness = evaluate_population(population)
    best_fitness = pop_with_fitness[0][0]
    best_individual = pop_with_fitness[0][1]

    # ak sa nasli poklady (fitness >= 10), odratame 10 bodov
    if best_fitness >= 10.0:
        best_fitness -= 10.0
        if not found_all_treasures:
            found_all_treasures = True
            extra_generations = find_better
            print(f"Poklady najdene v generacii {generation}!")
            print(f"Spustam {find_better} generacii na zlepsenie...")

    # ulozenie historie a vypis
    top_fitness_history.append(best_fitness)
    print(f"Generacia {generation}: top fitness = {best_fitness:.4f}")

    # ak je to nove maximum
    if best_fitness > best_overall_fitness:
        best_overall_fitness = best_fitness
        best_overall = best_individual[:]

    # ak sme nasli poklady, zmensime pocitadlo fixnych generacii
    if found_all_treasures:
        extra_generations -= 1
        if extra_generations <= 0:
            print(f"Ziadne dalsie generacie po najdeni pokladov.")
            break

    # --- tvorba novej generacie ---
    new_population = []

    # elitarstvo
    for i in range(elitism_count):
        new_population.append(pop_with_fitness[i][1])

    # krizenie a mutacia
    while len(new_population) < population_size:
        if typeof_selection == "ruleta":
            parent1 = roulette_selection(pop_with_fitness)
            parent2 = roulette_selection(pop_with_fitness)
        else:
            parent1 = tournament_selection(pop_with_fitness)
            parent2 = tournament_selection(pop_with_fitness)
        child = crossover(parent1, parent2)
        child = mutate(child, mutation_rate)
        new_population.append(child)

    population = new_population
    generation += 1

# --- Vypis najlepsieho jedinca ---
print("\nNajlepsi jedinec z evolucie:")
print(f"Top fitness = {best_overall_fitness:.4f}\n")

for i, instr in enumerate(best_overall):
    opcode = instr >> 6
    address = instr & 0b00111111
    match opcode:
        case 0:
            print(f"{i:02d}: INC {address:02d}")
        case 1:
            print(f"{i:02d}: DEC {address:02d}")
        case 2:
            print(f"{i:02d}: JMP {address:02d}")
        case 3:
            direction = vypis(best_overall, address)
            print(f"{i:02d}: OUT {address:02d} -> '{direction}'")

print("\n--- Overenie pohybu najlepsieho jedinca ---")
check(best_overall)

# --- Graf vyvoja fitness ---
plt.figure(figsize=(10, 5))
plt.plot(range(len(top_fitness_history)), top_fitness_history, marker='o', linestyle='-', color='b')
plt.xlabel("Generacia")
plt.ylabel("Top fitness")
plt.title("Evolucia - vyvoj najlepsieho fitness")
plt.grid(True)
plt.tight_layout()
plt.show()

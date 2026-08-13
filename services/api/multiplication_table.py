print("Simple Multiplication Table")
for i in range(1, 11):
    print(f"{i} *", end=" ")
for j in range(1, 11):
    print(j* i, end=" ")
    if j == 10:
        print()
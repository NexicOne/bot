path = "test.txt"

def count_words(lines):
    count = dict()
    for line in lines:
        words = line.split()
        for word in words:
            word = word.lower()
            word = word.strip(",")
            if not word in count:
                count[word] = 1
            else:
                count[word] += 1
    return count

def get_number(line):
    return line[1]


def sort_keys(dictionary, n):
    return sorted(dictionary.items(), key=get_number, reverse=True)[:n]


with open(path, encoding='utf-8') as f:
    lines = f.readlines()
    count = count_words(lines)
    print(count)
    print(sort_keys(count, 5))

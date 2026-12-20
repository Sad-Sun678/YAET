BANNER_SIZE = 50
BANNER = "=" * BANNER_SIZE

def calculate_center_space( text : str ) -> float:

    char_count = 0

    for char in text:
        char_count += 1

    banner_center = BANNER_SIZE / 2
    text_center = char_count / 2
    space_needed = banner_center - text_center - 2

    return space_needed


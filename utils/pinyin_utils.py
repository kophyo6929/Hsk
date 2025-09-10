import re
from pypinyin import pinyin, Style

def normalize_pinyin(pinyin_str: str) -> str:
    """
    Converts pinyin with numbers to pinyin with tone marks.
    Example: 'ni3 hao3' -> 'nǐ hǎo'
    """
    if not pinyin_str:
        return ""
    syllables = pinyin_str.split()
    toned_syllables = []
    for s in syllables:
        result = pinyin([s], style=Style.TONE, heteronym=False, errors='default')
        if result and result[0]:
            toned_syllables.append(result[0][0])
        else:
            toned_syllables.append(s) # Fallback
            
    return " ".join(toned_syllables)

def remove_pinyin_tones(pinyin_numeric: str) -> str:
    """
    Removes tone numbers and spaces from a numeric pinyin string.
    Example: 'ni3 hao3' -> 'nihao'
    """
    if not pinyin_numeric:
        return ""
    # Remove all digits 1-5 and all whitespace characters
    return re.sub(r'[1-5\s]', '', pinyin_numeric)
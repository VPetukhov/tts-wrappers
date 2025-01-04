import re
from typing import Union, List
import pydub


def split_by_sentence(text):
    splitted_text = re.split(r'(\.\.\.|\!|\?|\.)[^"]', text)
    sentences = []
    last_id = len(splitted_text)
    if re.match(r'(\.\.\.|\!|\?|\.)', splitted_text[-1]) is not None:
        last_id -= 1

    for i in range(0, last_id, 2):
        combined = splitted_text[i] + (splitted_text[i+1] if i+1 < len(splitted_text) else '')
        if len(combined.strip()) > 0:
            sentences.append(combined.strip())

    return sentences


def split_by_paragraph(text: str, period_pause: int = 10000, question_pause: int = 25000):
    paragraphs = text.split("\n")
    paragraphs = [p.strip() for p in paragraphs if len(p.strip()) > 0]
    pauses = [question_pause if p.endswith('?') else period_pause for p in paragraphs]

    return paragraphs, pauses


def split_sentences(text: str, sent_pause: int = 1.2, par_pause: int = 5):
    # TODO: separate pauses for periods and question marks
    text = re.sub(r"\n+", "\n", text)
    paragraphs = [p.strip() for p in text.split("\n") if len(p.strip()) > 0]

    all_sentences = []
    all_pauses = []
    for i,p in enumerate(paragraphs):
        blocks = [b.strip() for b in re.split(r"\[П(\d+)\]", p) if len(b.strip()) > 0]
        tbs = blocks[::2]
        tps = blocks[1::2]

        if len(tbs) == len(tps) + 1:
            if i == len(paragraphs) - 1:
                tps.append(0)
            else:
                tps.append(par_pause)
        elif len(tbs) != len(tps):
            raise ValueError("Incorrect number of pauses")

        for tb, tp in zip(tbs, tps):
            sentences = split_by_sentence(tb)
            pauses = [int(sent_pause * 1000)] * len(sentences)
            pauses[-1] = int(tp) * 1000

            all_sentences.extend(sentences)
            all_pauses.extend(pauses)

    return all_sentences, all_pauses


def concatenate_audio(segments, pauses: Union[int, List] = 0):
    if isinstance(pauses, int):
        pauses = [pauses] * len(segments)

    result = pydub.AudioSegment.silent(duration=0)
    for p,seg in zip(pauses, segments):
        result += seg
        result += pydub.AudioSegment.silent(duration=p)

    return result


def get_pauses_per_sentence(sents_per_paragraph: list[list[str]], par_pauses: list[int], sent_pause: int = 1200):
    sent_pauses = []
    for pause,p_sents in zip(par_pauses, sents_per_paragraph):
        sent_pauses.extend([sent_pause] * len(p_sents))
        sent_pauses[-1] = pause

    return sent_pauses


def extract_slide_marks(text: str):
    slide_mark_re = r"\[\d+.?\d*\] ?"
    start_sent_per_mark = [split_by_sentence(s)[0] for s in re.split(slide_mark_re, text) if len(s.strip()) > 0]
    marks = [m.strip()[1:-1] for m in re.findall(slide_mark_re, text)]
    text = re.sub(slide_mark_re, "", text)
    return start_sent_per_mark, text, marks
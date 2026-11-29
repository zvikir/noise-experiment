# -*- coding: utf-8 -*-
"""
Music (happy / scary) x Breathing (meditative / regular) -- 2x2 within-subjects
Serial-addition task inspired by PVSAT, self-paced.

Fixed sequence (same for all participants):
    1. Task block (60 s) + scary music     (regular breathing)
    2. Task block (60 s) + happy music     (regular breathing)
    3. 40 s guided meditative breathing
    4. Task block (60 s) + scary music     (after meditative breathing)
    5. Task block (60 s) + happy music     (after meditative breathing)
After each task block: (optional) short manipulation-check ratings.

Output (folder data/):
    <id>_<date>_trials.csv   - one row per answered item
    <id>_<date>_summary.csv  - accuracy (%) and mean RT of correct answers (ms) per condition
    all_participants_wide.csv - one row per participant (wide format, ready for RM-ANOVA)

Run with PsychoPy Standalone (Coder -> Run) on Windows / Linux / macOS,
or:  python experiment.py   (Windows: run_windows.bat, macOS: run_mac.command, Linux: ./run.sh)
Press ESC at any time to quit (data collected so far is saved).
"""
from psychopy import prefs
# Cross-platform (Windows / Linux / macOS).
# 'sounddevice' plays through the system mixer (WASAPI/MME on Windows, PipeWire/Pulse on Linux)
# and can play several files one after the other. PTB may lock the device after the first
# sound on some systems. Background-music timing is not critical, RTs are measured separately.
prefs.hardware['audioLib'] = ['sounddevice', 'ptb', 'pyo', 'pygame']

from psychopy import visual, core, event, gui, sound, logging  # noqa: E402
from psychopy.hardware import keyboard  # noqa: E402
import csv  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import random  # noqa: E402
import statistics  # noqa: E402
from datetime import datetime  # noqa: E402

# =============================================================================
# CONFIGURATION  (change here)
# =============================================================================
HERE = os.path.dirname(os.path.abspath(__file__))

MUSIC_FILES = {
    'happy': os.path.join(HERE, 'stimuli', 'happy.wav'),   # major, fast
    'scary': os.path.join(HERE, 'stimuli', 'scary.wav'),   # minor, slow
}
MUSIC_VOLUME = 0.8

BLOCK_DURATION = 60.0            # s, task time per condition (4 x 60 s = 4 min)
BREATHING_DURATION = 40.0        # s, meditative breathing between the two halves
INHALE_S = 4.0                   # meditative breathing: inhale seconds
EXHALE_S = 6.0                   # meditative breathing: exhale seconds (4+6 = 6 breaths/min)

NUMBER_MIN, NUMBER_MAX = 1, 9    # digits presented
NUMBER_DURATION = 1.0            # s, how long each digit stays on screen (then disappears)
ISI = 0.3                        # s, blank between answer and next digit
FIRST_NUMBER_GAP = 0.5           # s, blank after the first digit of a block
MAX_ANSWER_DIGITS = 2

N_PRACTICE = 10                  # practice items (with feedback, without music)
PRACTICE_MIN_ACC = 70            # %, below this the participant is offered to repeat practice

MANIPULATION_CHECK = True        # ratings (1-9) after each block

FULLSCREEN = True
BG_COLOR = 'black'
TEXT_COLOR = 'white'
FONT = 'Arial'                   # must contain Hebrew glyphs

# Fixed experiment sequence: ('task', music, breathing) or ('breathing',)
SEQUENCE = [
    ('task', 'scary', 'regular'),
    ('task', 'happy', 'regular'),
    ('breathing',),
    ('task', 'scary', 'meditative'),
    ('task', 'happy', 'meditative'),
]
COND_CODE = {('happy', 'meditative'): 'HM', ('happy', 'regular'): 'HR',
             ('scary', 'meditative'): 'SM', ('scary', 'regular'): 'SR'}

# =============================================================================
# PARTICIPANT INFO
# =============================================================================
info = {'participant': '', 'age': '', 'gender': ['', 'female', 'male', 'other']}
dlg = gui.DlgFromDict(info, title='Music x Breathing - PVSAT',
                      order=['participant', 'age', 'gender'])
if not dlg.OK or not str(info['participant']).strip():
    core.quit()

pid = str(info['participant']).strip()
date_str = datetime.now().strftime('%Y-%m-%d_%H%M')
DATA_DIR = os.path.join(HERE, 'data')
os.makedirs(DATA_DIR, exist_ok=True)
base = os.path.join(DATA_DIR, f'{pid}_{date_str}')
logging.LogFile(base + '.log', level=logging.WARNING)

TRIAL_FIELDS = ['participant', 'age', 'gender', 'phase', 'block_num', 'condition',
                'music', 'breathing', 'trial', 'prev_number', 'number', 'correct_answer',
                'response', 'correct', 'rt_ms', 'first_key_rt_ms', 'block_time_s']
trial_file = open(base + '_trials.csv', 'w', newline='', encoding='utf-8-sig')
trial_writer = csv.DictWriter(trial_file, fieldnames=TRIAL_FIELDS)
trial_writer.writeheader()

ratings = {}          # condition code -> dict of ratings
block_results = []    # summaries per block

# =============================================================================
# WINDOW & STIMULI
# =============================================================================
win = visual.Window(fullscr=FULLSCREEN, size=(1280, 800), color=BG_COLOR, units='height',
                    allowGUI=False)
win.mouseVisible = False
kb = keyboard.Keyboard()


def heb(text, pos=(0, 0), height=0.04, wrap=1.4, color=TEXT_COLOR):
    """Hebrew (RTL) text stimulus."""
    return visual.TextStim(win, text=text, pos=pos, height=height, wrapWidth=wrap,
                           color=color, font=FONT, languageStyle='RTL', alignText='center')


number_stim = visual.TextStim(win, text='', height=0.18, color=TEXT_COLOR, font=FONT, pos=(0, 0.08))
answer_stim = visual.TextStim(win, text='', height=0.08, color='yellow', font=FONT, pos=(0, -0.15))
answer_box = visual.Rect(win, width=0.25, height=0.11, pos=(0, -0.15), lineColor='grey',
                         fillColor=None, lineWidth=2)
answer_label = heb('הקלד/י את הסכום ולחצ/י Enter', pos=(0, -0.26), height=0.03, color='grey')
fixation = visual.TextStim(win, text='+', height=0.08, color=TEXT_COLOR)
feedback_stim = heb('', pos=(0, -0.35), height=0.045)

DIGIT_KEYS = [str(i) for i in range(10)] + [f'num_{i}' for i in range(10)] + \
    [f'kp_{i}' for i in range(10)]
ENTER_KEYS = ['return', 'num_enter', 'enter', 'kp_enter']
ALL_KEYS = DIGIT_KEYS + ENTER_KEYS + ['backspace', 'escape']


# =============================================================================
# HELPERS
# =============================================================================
def save_and_quit():
    """Save whatever we have and exit."""
    try:
        sound_stop_all()
    except Exception:
        pass
    write_summaries()
    trial_file.close()
    win.close()
    core.quit()


def check_escape():
    if kb.getKeys(['escape'], waitRelease=False, clear=True):
        save_and_quit()


def show_text(text, keys=('space',), height=0.04, footer='לחצ/י על מקש הרווח כדי להמשיך'):
    stim = heb(text, height=height)
    foot = heb(footer, pos=(0, -0.42), height=0.028, color='grey') if footer else None
    kb.clearEvents()
    while True:
        stim.draw()
        if foot:
            foot.draw()
        win.flip()
        pressed = kb.getKeys(list(keys) + ['escape'], waitRelease=False)
        for k in pressed:
            if k.name == 'escape':
                save_and_quit()
            return k.name


def wait(seconds, draw_fn=None):
    clock = core.Clock()
    while clock.getTime() < seconds:
        if draw_fn:
            draw_fn()
        win.flip()
        check_escape()


_active_sounds = []
_music = {}   # preloaded once, reused (avoids reopening the audio device)


def load_music():
    for kind, path in MUSIC_FILES.items():
        _music[kind] = sound.Sound(path, loops=-1, volume=MUSIC_VOLUME)


def start_music(kind):
    snd = _music[kind]
    snd.play()
    _active_sounds.append(snd)
    return snd


def sound_stop_all():
    while _active_sounds:
        _active_sounds.pop().stop()


def key_to_digit(name):
    """'7', 'num_7', 'kp_7', 'keypad7' ... -> '7' (key names differ between OSs/backends)."""
    name = (name or '').lower()
    for prefix in ('num_', 'kp_', 'kp', 'keypad_', 'keypad'):
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    return name if name.isdigit() and len(name) == 1 else None


# =============================================================================
# BREATHING PHASE
# =============================================================================
def breathing_phase(duration=BREATHING_DURATION):
    """Guided meditative breathing (expanding / shrinking circle)."""
    show_text('שלב נשימה\n\n'
              f'ב-{duration:.0f} השניות הקרובות נבצע נשימות איטיות ועמוקות.\n\n'
              'כאשר העיגול גדל - שאפ/י אוויר לאט דרך האף.\n'
              'כאשר העיגול קטן - נשפ/י לאט דרך הפה.\n\n'
              'נסה/י לעקוב אחרי העיגול לאורך כל הזמן.')
    circle = visual.Circle(win, radius=0.1, edges=128, fillColor='#3a7bd5',
                           lineColor='#9cc3ff', lineWidth=3, opacity=0.8)
    label = heb('', pos=(0, 0.4), height=0.05)
    cycle = INHALE_S + EXHALE_S
    r_min, r_max = 0.06, 0.28
    clock = core.Clock()
    while clock.getTime() < duration:
        t = clock.getTime() % cycle
        if t < INHALE_S:
            p = t / INHALE_S
            label.text = 'שאיפה...'
        else:
            p = 1 - (t - INHALE_S) / EXHALE_S
            label.text = 'נשיפה...'
        eased = 0.5 - 0.5 * math.cos(math.pi * p)   # smooth (cosine) easing
        circle.radius = r_min + (r_max - r_min) * eased
        circle.draw()
        label.draw()
        win.flip()
        check_escape()


# =============================================================================
# SERIAL ADDITION TASK
# =============================================================================
def next_number(prev):
    choices = [n for n in range(NUMBER_MIN, NUMBER_MAX + 1) if n != prev]
    return random.choice(choices)


def run_task(phase, block_num=0, music=None, breathing=None, duration=None,
             n_trials=None, feedback=False):
    """Runs serial-addition items until `duration` seconds pass or `n_trials` answered.
    Returns list of trial dicts (completed items only)."""
    cond = COND_CODE.get((music, breathing), 'practice')
    trials = []

    wait(1.0, fixation.draw)
    block_clock = core.Clock()

    def time_up():
        return duration is not None and block_clock.getTime() >= duration

    # ---- first number (memorise only) ----
    prev = next_number(None)
    number_stim.text = str(prev)
    first_label = heb('זכור/י את המספר', pos=(0, -0.15), height=0.035, color='grey')
    wait(NUMBER_DURATION, lambda: (number_stim.draw(), first_label.draw()))
    wait(FIRST_NUMBER_GAP)

    trial_n = 0
    while True:
        if time_up() or (n_trials is not None and trial_n >= n_trials):
            break
        cur = next_number(prev)
        correct_answer = prev + cur
        number_stim.text = str(cur)
        typed = ''
        first_key_rt = None
        rt = None

        trial_clock = core.Clock()
        kb.clearEvents()
        win.callOnFlip(kb.clock.reset)
        win.callOnFlip(trial_clock.reset)
        aborted = False
        while True:
            if trial_clock.getTime() < NUMBER_DURATION:
                number_stim.draw()
            answer_box.draw()
            answer_stim.text = typed
            answer_stim.draw()
            answer_label.draw()
            win.flip()

            for k in kb.getKeys(ALL_KEYS, waitRelease=False):
                if k.name == 'escape':
                    save_and_quit()
                d = key_to_digit(k.name)
                if d is not None:
                    if first_key_rt is None:
                        first_key_rt = k.rt
                    if len(typed) < MAX_ANSWER_DIGITS:
                        typed += d
                elif k.name == 'backspace':
                    typed = typed[:-1]
                elif k.name in ENTER_KEYS and typed:
                    rt = k.rt
                    break
            if rt is not None:
                break
            if time_up():
                aborted = True   # item not completed -> not counted
                break
        if aborted:
            break

        trial_n += 1
        is_correct = int(int(typed) == correct_answer)
        row = {
            'participant': pid, 'age': info['age'], 'gender': info['gender'],
            'phase': phase, 'block_num': block_num,
            'condition': cond, 'music': music or '', 'breathing': breathing or '',
            'trial': trial_n, 'prev_number': prev, 'number': cur,
            'correct_answer': correct_answer, 'response': typed, 'correct': is_correct,
            'rt_ms': round(rt * 1000, 1),
            'first_key_rt_ms': round(first_key_rt * 1000, 1) if first_key_rt is not None else '',
            'block_time_s': round(block_clock.getTime(), 3),
        }
        trial_writer.writerow(row)
        trial_file.flush()
        trials.append(row)

        if feedback:
            if is_correct:
                feedback_stim.text, feedback_stim.color = 'נכון!', 'lightgreen'
            else:
                feedback_stim.text = f'טעות. {prev} + {cur} = {correct_answer}'
                feedback_stim.color = 'tomato'
            wait(1.2, feedback_stim.draw)

        prev = cur
        wait(ISI)

    return trials


def summarize(trials):
    n = len(trials)
    n_corr = sum(t['correct'] for t in trials)
    acc = 100.0 * n_corr / n if n else float('nan')
    rts = [t['rt_ms'] for t in trials if t['correct']]
    mean_rt = statistics.mean(rts) if rts else float('nan')
    return n, n_corr, acc, mean_rt


# =============================================================================
# MANIPULATION CHECK
# =============================================================================
def rating(question, low, high):
    key = show_text(f'{question}\n\n1 = {low}          9 = {high}\n\n'
                    'הקש/י מספר בין 1 ל-9',
                    keys=[str(i) for i in range(1, 10)] + [f'num_{i}' for i in range(1, 10)],
                    footer=None)
    return int(key_to_digit(key))


def manipulation_check(cond):
    ratings[cond] = {
        'music_valence': rating('עד כמה המוזיקה ששמעת הייתה שמחה או מפחידה?',
                                'מפחידה מאוד', 'שמחה מאוד'),
        'relaxation': rating('עד כמה את/ה מרגיש/ה רגוע/ה כרגע?',
                             'לא רגוע/ה בכלל', 'רגוע/ה מאוד'),
    }


# =============================================================================
# OUTPUT
# =============================================================================
_summaries_written = False


def write_summaries():
    global _summaries_written
    if not block_results or _summaries_written:
        return
    _summaries_written = True
    with open(base + '_summary.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['participant', 'block_num', 'condition', 'music', 'breathing',
                    'n_items', 'n_correct', 'accuracy_pct', 'mean_rt_correct_ms',
                    'rating_music_valence', 'rating_relaxation'])
        for b in block_results:
            r = ratings.get(b['condition'], {})
            w.writerow([pid, b['block_num'], b['condition'], b['music'], b['breathing'],
                        b['n'], b['n_corr'], round(b['acc'], 2), round(b['rt'], 1),
                        r.get('music_valence', ''), r.get('relaxation', '')])

    # wide format: one row per participant (for repeated-measures ANOVA)
    wide_path = os.path.join(DATA_DIR, 'all_participants_wide.csv')
    header = ['participant', 'age', 'gender', 'date']
    for c in ['HM', 'HR', 'SM', 'SR']:
        header += [f'acc_{c}', f'rt_{c}', f'n_{c}', f'valence_{c}', f'relax_{c}']
    row = {'participant': pid, 'age': info['age'], 'gender': info['gender'],
           'date': date_str}
    for b in block_results:
        c = b['condition']
        r = ratings.get(c, {})
        row.update({f'acc_{c}': round(b['acc'], 2), f'rt_{c}': round(b['rt'], 1),
                    f'n_{c}': b['n'], f'valence_{c}': r.get('music_valence', ''),
                    f'relax_{c}': r.get('relaxation', '')})
    new_file = not os.path.exists(wide_path)
    with open(wide_path, 'a', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=header)
        if new_file:
            w.writeheader()
        w.writerow(row)


# =============================================================================
# EXPERIMENT FLOW
# =============================================================================
show_text('ברוכים הבאים לניסוי!\n\n'
          'בניסוי זה תבצע/י מטלת חיבור של מספרים, בזמן שתשמע/י מוזיקה ברקע.\n'
          'באמצע הניסוי יהיה תרגיל נשימה קצר.\n\n'
          'אנא ודא/י שהאוזניות על ראשך ושעוצמת השמע נוחה.')

show_text('הסבר המטלה\n\n'
          'על המסך יופיעו מספרים, אחד אחרי השני. כל מספר יופיע וייעלם.\n\n'
          'זכור/י את המספר הראשון.\n'
          'מהמספר השני והלאה - חבר/י כל מספר חדש למספר שהופיע ממש לפניו\n'
          '(ולא לתוצאה שחישבת קודם).\n\n'
          'הקלד/י את התשובה ולחצ/י Enter. המספר הבא יופיע מיד אחרי תשובתך.\n'
          'עבוד/י מהר ככל האפשר, אך בלי לוותר על הדיוק.', height=0.035)

show_text('דוגמה:\n\n'
          'מופיע 6  ←  רק לזכור\n'
          'מופיע 3  ←  מקלידים 9   (6 + 3)\n'
          'מופיע 4  ←  מקלידים 7   (3 + 4)\n'
          'מופיע 2  ←  מקלידים 6   (4 + 2)\n\n'
          'כעת נתחיל בתרגול קצר, עם משוב.')

# ---- practice ----
while True:
    practice = run_task('practice', n_trials=N_PRACTICE, feedback=True)
    _, _, p_acc, _ = summarize(practice)
    if p_acc >= PRACTICE_MIN_ACC:
        show_text(f'סיימת את התרגול!\nדיוק: {p_acc:.0f}%\n\n'
                  'כעת יתחיל הניסוי עצמו. במהלכו לא יוצג משוב.')
        break
    key = show_text(f'דיוק בתרגול: {p_acc:.0f}%\n\n'
                    'זכור/י: מחברים כל מספר רק למספר שהופיע ממש לפניו.\n\n'
                    'לחצ/י R כדי לתרגל שוב, או רווח כדי להמשיך לניסוי.',
                    keys=['r', 'space'], footer=None)
    if key == 'space':
        break

# ---- experimental sequence ----
load_music()
n_blocks = sum(1 for step in SEQUENCE if step[0] == 'task')
block_num = 0
for step_i, step in enumerate(SEQUENCE):
    if step[0] == 'breathing':
        breathing_phase()
        continue

    _, music, breathing = step
    block_num += 1
    cond = COND_CODE[(music, breathing)]
    show_text(f'חלק {block_num} מתוך {n_blocks}\n\n'
              'כעת תתחיל המטלה, עם מוזיקה ברקע.\n\n'
              'זכור/י: חבר/י כל מספר חדש למספר שהופיע ממש לפניו.')
    start_music(music)
    trials = run_task('test', block_num=block_num, music=music, breathing=breathing,
                      duration=BLOCK_DURATION)
    sound_stop_all()

    n, n_corr, acc, rt = summarize(trials)
    block_results.append({'block_num': block_num, 'condition': cond, 'music': music,
                          'breathing': breathing, 'n': n, 'n_corr': n_corr,
                          'acc': acc, 'rt': rt})
    if MANIPULATION_CHECK:
        manipulation_check(cond)
    next_is_task = step_i + 1 < len(SEQUENCE) and SEQUENCE[step_i + 1][0] == 'task'
    if next_is_task:
        show_text('החלק הסתיים.\n\nאפשר לנוח רגע.\nכשתהיה/י מוכנ/ה, לחצ/י רווח להמשך.')
    elif step_i + 1 < len(SEQUENCE):
        show_text('החלק הסתיים.\n\nכעת נעבור לתרגיל נשימה קצר.')

write_summaries()
show_text('הניסוי הסתיים!\n\nתודה רבה על השתתפותך.', footer='לחצ/י רווח ליציאה')

trial_file.close()
win.close()
core.quit()

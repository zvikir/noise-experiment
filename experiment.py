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
import textwrap  # noqa: E402
from datetime import datetime  # noqa: E402
from pyglet.window import key as pyglet_key  # noqa: E402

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
SHOW_CONSENT = True              # informed-consent screen before the experiment starts
CONSENT_FILE = os.path.join(HERE, 'consent_form.txt')
RESEARCHER_CONTACT = ''          # optional: researcher name / email shown on consent form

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
base = os.path.join(DATA_DIR, f'{pid}_{date_str}')

TRIAL_FIELDS = ['participant', 'age', 'gender', 'phase', 'block_num', 'condition',
                'music', 'breathing', 'trial', 'prev_number', 'number', 'correct_answer',
                'response', 'correct', 'rt_ms', 'first_key_rt_ms', 'block_time_s']
trial_file = None
trial_writer = None


def init_data_files():
    """Open log and trial CSV files (called only after informed consent)."""
    global trial_file, trial_writer
    os.makedirs(DATA_DIR, exist_ok=True)
    logging.LogFile(base + '.log', level=logging.WARNING)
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


def heb(text, pos=(0, 0), height=0.04, wrap=1.4, color=TEXT_COLOR, align='center', bold=False):
    """Hebrew (RTL) text stimulus."""
    return visual.TextStim(win, text=text, pos=pos, height=height, wrapWidth=wrap,
                           color=color, font=FONT, languageStyle='RTL', alignText=align,
                           bold=bold)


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
    if trial_file is not None:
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
# INFORMED CONSENT
# =============================================================================
def _wrap_rtl_lines(text, max_chars=74):
    """Wrap logical Hebrew lines before PsychoPy applies BiDi (prevents reversed wrapping)."""
    out = []
    for line in text.splitlines():
        if len(line) <= max_chars:
            out.append(line)
        else:
            out.extend(textwrap.wrap(line, width=max_chars, break_long_words=False))
    return '\n'.join(out)


def load_consent_text():
    """Load title, body, and declaration from CONSENT_FILE."""
    with open(CONSENT_FILE, 'r', encoding='utf-8-sig') as f:
        raw = f.read().strip()

    if '\n---' in raw:
        top_part, decl_part = raw.split('\n---', 1)
        decl_text = _wrap_rtl_lines(decl_part.strip())
    else:
        top_part, decl_text = raw, ''

    lines = [ln for ln in top_part.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    title_text = lines[0].strip() if lines else 'טופס הסכמה מדעת להשתתפות בניסוי'
    body_raw = '\n'.join(lines[1:]).strip()
    if RESEARCHER_CONTACT.strip():
        body_raw += f'\n  פרטי קשר: {RESEARCHER_CONTACT.strip()}'
    return title_text, _wrap_rtl_lines(body_raw), decl_text


def save_signed_consent(name_val, sig_val, has_drawn_sig, date_val):
    """Save signed consent separately from anonymous task data (data/consents/)."""
    consents_dir = os.path.join(DATA_DIR, 'consents')
    os.makedirs(consents_dir, exist_ok=True)
    ts = datetime.now().strftime('%Y-%m-%d_%H%M%S')
    img_name = f'consent_{ts}.png'
    saved_img = ''
    try:
        frame = win.getMovieFrame(buffer='front')
        frame.save(os.path.join(consents_dir, img_name))
        win.movieFrames.clear()
        saved_img = img_name
    except Exception:
        pass

    csv_path = os.path.join(consents_dir, 'consents.csv')
    is_new = not os.path.exists(csv_path)
    with open(csv_path, 'a', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        if is_new:
            w.writerow(['timestamp', 'date', 'name', 'signature_text',
                        'drawn_signature', 'screenshot'])
        w.writerow([ts, date_val, name_val, sig_val,
                    'yes' if has_drawn_sig else 'no', saved_img])


def consent_screen():
    """Interactive informed-consent form with Name, Signature (mouse/typed), and auto Date."""
    title_text, body_text, decl_text = load_consent_text()

    title = heb(title_text, pos=(0, 0.44), height=0.034, bold=True)
    body = heb(body_text, pos=(-0.08, 0.17), height=0.0215, wrap=0.95, align='right')
    decl = heb(decl_text, pos=(0, -0.115), height=0.022, wrap=1.35, color='#ffe082')

    # Three fields in RTL order (right -> left): Name | Signature | Date
    name_lbl = heb('שם מלא:', pos=(0.43, -0.185), height=0.021, color='lightgrey')
    name_box = visual.Rect(win, width=0.36, height=0.072, pos=(0.43, -0.252),
                           fillColor='#141414', lineColor='#4da3ff', lineWidth=2.5)
    name_txt = heb('', pos=(0.43, -0.252), height=0.024, wrap=0.33)

    sig_lbl = heb('חתימה (בעכבר או בהקלדה):', pos=(-0.02, -0.185), height=0.021, color='lightgrey')
    sig_w, sig_h = 0.42, 0.082
    sig_cx, sig_cy = -0.02, -0.252
    sig_box = visual.Rect(win, width=sig_w, height=sig_h, pos=(sig_cx, sig_cy),
                          fillColor='#141414', lineColor='grey', lineWidth=1.5)
    sig_txt = heb('', pos=(sig_cx, sig_cy), height=0.024, wrap=0.39, color='#90caf9')
    clear_btn = visual.Rect(win, width=0.085, height=0.032, pos=(-0.185, -0.315),
                            fillColor='#2b2b2b', lineColor='grey', lineWidth=1)
    clear_lbl = heb('נקה', pos=(-0.185, -0.315), height=0.018, color='lightgrey')

    date_lbl = heb('תאריך:', pos=(-0.44, -0.185), height=0.021, color='lightgrey')
    date_box = visual.Rect(win, width=0.28, height=0.072, pos=(-0.44, -0.252),
                           fillColor='#141414', lineColor='grey', lineWidth=1.5)
    date_txt = visual.TextStim(win, text='', pos=(-0.44, -0.252), height=0.024,
                               color='white', font=FONT)

    warn_stim = heb('', pos=(0, -0.355), height=0.021, wrap=1.35, color='tomato')

    approve_btn = visual.Rect(win, width=0.38, height=0.06, pos=(0.20, -0.425),
                              fillColor='#2e7d32', lineColor='#81c784', lineWidth=2)
    approve_lbl = heb('אישור והמשך לניסוי (Enter)', pos=(0.20, -0.425), height=0.022, bold=True)

    decline_btn = visual.Rect(win, width=0.34, height=0.06, pos=(-0.22, -0.425),
                              fillColor='#3a3a3a', lineColor='#888888', lineWidth=1.5)
    decline_lbl = heb('איני מסכימ/ה - יציאה (ESC)', pos=(-0.22, -0.425), height=0.021)

    field_order = ['name', 'sig', 'date']
    max_len = {'name': 32, 'sig': 32, 'date': 16}
    fields = {
        'name': '',
        'sig': '',
        'date': datetime.now().strftime('%d/%m/%Y'),
    }
    state = {'active': 'name', 'submit': False, 'warning': ''}
    strokes = []          # list of vertex lists
    stroke_stims = []     # matching ShapeStim objects
    cur_stroke = []
    drawing_sig = False
    was_down = False

    def on_text(ch):
        if ch == '\t':
            idx = field_order.index(state['active'])
            state['active'] = field_order[(idx + 1) % len(field_order)]
            return
        if ch in ('\r', '\n'):
            state['submit'] = True
            return
        act = state['active']
        if ch.isprintable() and len(fields[act]) < max_len[act]:
            fields[act] += ch
            state['warning'] = ''

    def on_text_motion(motion):
        if motion in (pyglet_key.MOTION_BACKSPACE, pyglet_key.MOTION_DELETE):
            act = state['active']
            fields[act] = fields[act][:-1]

    def draw_all(show_cursor=True):
        blink = show_cursor and (cursor_clock.getTime() % 1.0 < 0.55)
        for key_name, box in (('name', name_box), ('sig', sig_box), ('date', date_box)):
            is_act = show_cursor and (state['active'] == key_name)
            box.lineColor = '#4da3ff' if is_act else 'grey'
            box.lineWidth = 2.5 if is_act else 1.5

        cur_n = '|' if (blink and state['active'] == 'name') else ''
        cur_s = '|' if (blink and state['active'] == 'sig' and not strokes) else ''
        cur_d = '|' if (blink and state['active'] == 'date') else ''

        name_txt.text = (fields['name'] + cur_n) if (fields['name'] or cur_n) else ''
        sig_txt.text = (fields['sig'] + cur_s) if (fields['sig'] or cur_s) else ''
        date_txt.text = fields['date'] + cur_d

        title.draw()
        body.draw()
        if decl_text:
            decl.draw()
        name_lbl.draw()
        name_box.draw()
        name_txt.draw()

        sig_lbl.draw()
        sig_box.draw()
        sig_txt.draw()
        for st in stroke_stims:
            st.draw()
        clear_btn.draw()
        clear_lbl.draw()

        date_lbl.draw()
        date_box.draw()
        date_txt.draw()

        if show_cursor and state['warning']:
            warn_stim.text = state['warning']
            warn_stim.draw()

        approve_btn.draw()
        approve_lbl.draw()
        decline_btn.draw()
        decline_lbl.draw()

    win.mouseVisible = True
    mouse = event.Mouse(win=win)
    cursor_clock = core.Clock()
    kb.clearEvents()
    has_win_handle = hasattr(win, 'winHandle') and hasattr(win.winHandle, 'push_handlers')
    if has_win_handle:
        win.winHandle.push_handlers(on_text=on_text, on_text_motion=on_text_motion)

    sig_xmin = sig_cx - sig_w / 2 + 0.008
    sig_xmax = sig_cx + sig_w / 2 - 0.008
    sig_ymin = sig_cy - sig_h / 2 + 0.008
    sig_ymax = sig_cy + sig_h / 2 - 0.008

    try:
        while True:
            draw_all(show_cursor=True)
            win.flip()

            # ---- mouse interaction ----
            down = bool(mouse.getPressed()[0])
            mx, my = mouse.getPos()
            if down and not was_down:
                if sig_box.contains((mx, my)):
                    state['active'] = 'sig'
                    state['warning'] = ''
                    drawing_sig = True
                    cur_stroke = [(mx, my)]
                elif name_box.contains((mx, my)):
                    state['active'] = 'name'
                    state['warning'] = ''
                elif date_box.contains((mx, my)):
                    state['active'] = 'date'
                    state['warning'] = ''
                elif clear_btn.contains((mx, my)):
                    strokes.clear()
                    stroke_stims.clear()
                    fields['sig'] = ''
                    state['active'] = 'sig'
                    state['warning'] = ''
                elif approve_btn.contains((mx, my)):
                    state['submit'] = True
                elif decline_btn.contains((mx, my)):
                    win.close()
                    core.quit()
            elif down and was_down and drawing_sig:
                cx = max(sig_xmin, min(sig_xmax, mx))
                cy = max(sig_ymin, min(sig_ymax, my))
                lx, ly = cur_stroke[-1]
                if math.hypot(cx - lx, cy - ly) > 0.003:
                    cur_stroke.append((cx, cy))
                    if len(cur_stroke) == 2:
                        strokes.append(cur_stroke)
                        stroke_stims.append(visual.ShapeStim(
                            win, vertices=cur_stroke, closeShape=False,
                            fillColor=None, lineColor='#90caf9', lineWidth=2.5))
                    elif len(cur_stroke) > 2:
                        stroke_stims[-1].vertices = cur_stroke
            elif not down and was_down and drawing_sig:
                drawing_sig = False
                cur_stroke = []
            was_down = down

            # ---- keyboard Esc / Enter ----
            for k in kb.getKeys(['escape'] + ENTER_KEYS, waitRelease=False):
                if k.name == 'escape':
                    win.close()
                    core.quit()
                if k.name in ENTER_KEYS:
                    state['submit'] = True

            if state['submit']:
                state['submit'] = False
                has_name = bool(fields['name'].strip())
                has_sig = bool(fields['sig'].strip()) or bool(strokes)
                has_date = bool(fields['date'].strip())
                if has_name and not has_sig and state['active'] == 'name':
                    state['active'] = 'sig'
                    state['warning'] = 'נא להוסיף חתימה (בעכבר או בהקלדה) וללחוץ Enter לאישור'
                elif not (has_name and has_sig and has_date):
                    if not has_name:
                        state['active'] = 'name'
                    elif not has_sig:
                        state['active'] = 'sig'
                    else:
                        state['active'] = 'date'
                    state['warning'] = 'נא למלא שם מלא, חתימה ותאריך לפני המשך הניסוי'
                else:
                    draw_all(show_cursor=False)
                    win.flip()
                    save_signed_consent(fields['name'].strip(), fields['sig'].strip(),
                                        bool(strokes), fields['date'].strip())
                    return
    finally:
        if has_win_handle:
            win.winHandle.remove_handlers(on_text=on_text, on_text_motion=on_text_motion)
        win.mouseVisible = False
        kb.clearEvents()


# =============================================================================
# EXPERIMENT FLOW
# =============================================================================
if SHOW_CONSENT:
    consent_screen()
init_data_files()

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

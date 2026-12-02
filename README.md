# ניסוי: מוזיקה × נשימה – מטלת חיבור סדרתי (בהשראת PVSAT)

## קבצים
| קובץ | תיאור |
|---|---|
| `experiment.py` | הניסוי (PsychoPy Coder) |
| `consent_form.txt` | נוסח טופס ההסכמה מדעת המוצג בתחילת הניסוי |
| `run_windows.bat` / `setup_windows.bat` | הרצה והתקנה ב-Windows |
| `run_mac.command` / `setup_mac.command` | הרצה והתקנה ב-macOS |
| `run.sh` | הרצה בלינוקס |
| `make_placeholder_music.py` | מייצר מוזיקה סינתטית לבדיקות בלבד (`stimuli/placeholder/`) |
| `stimuli/` | קובצי המוזיקה: `happy.wav` (הומר מ-`happy-chill.mpeg`) ו-`scary.wav` (הומר מ-`scary.mpeg`) |
| `data/` | נוצר אוטומטית ומכיל את קובצי התוצאות |

## הרצה

### Windows
**אפשרות א' (מומלצת):** מתקינים את [PsychoPy Standalone](https://www.psychopy.org/download.html), פותחים את `experiment.py` ב-Coder ולוחצים Run (▶).

**אפשרות ב' (Python רגיל):** מתקינים [Python 3.10](https://www.python.org/downloads/release/python-31011/), ואז:
1. מריצים פעם אחת `setup_windows.bat`, שיוצר סביבה וירטואלית (`.venv-win`) ומתקין בה את PsychoPy.
2. מריצים את הניסוי עם `run_windows.bat`.

> מעתיקים את כל התיקייה, כולל `stimuli/`. את `.venv` (סביבת הלינוקס) אין צורך להעתיק, לא ל-Windows ולא ל-Mac.

### macOS
**אפשרות א' (מומלצת):** מתקינים את [PsychoPy Standalone](https://www.psychopy.org/download.html) (קובץ `.dmg`), פותחים את `experiment.py` ב-Coder ולוחצים Run (▶).

**אפשרות ב' (Python רגיל):** מתקינים [Python 3.10](https://www.python.org/downloads/release/python-31011/) (macOS installer), ואז:
1. לוחצים פעמיים על `setup_mac.command` (פעם אחת בלבד). הקובץ יוצר סביבה וירטואלית (`.venv-mac`) ומתקין בה את PsychoPy.
2. מריצים את הניסוי בלחיצה כפולה על `run_mac.command`.

> **בהרצה הראשונה ב-Mac:**
> - אם מופיעה הודעה שהקובץ ממפתח לא מזוהה: קליק ימני על הקובץ ← Open ← Open.
> - אם הקובץ לא נפתח בלחיצה כפולה: בטרמינל מריצים `chmod +x *.command` בתוך התיקייה, או `bash setup_mac.command`.
> - כדי שהקלדות יימדדו, צריך לאשר ל-Terminal (או ל-PsychoPy) גישה ב-**System Settings ← Privacy & Security ← Input Monitoring** (ולפעמים גם **Accessibility**), ואז לפתוח את התוכנה מחדש.

### Linux
1. PsychoPy מותקן בסביבה וירטואלית בתוך התיקייה (`.venv`, Python 3.10). מריצים `./run.sh`.

### בשתי המערכות
- ממלאים את מספר הנבדק, הגיל והמגדר.
- ESC יוצא מהניסוי בכל שלב ושומר את מה שנאסף עד אז.

## מהלך הניסוי
0. **טופס הסכמה מדעת** (`consent_form.txt`) עם מילוי **שם מלא**, **חתימה** (בציור בעכבר או בהקלדה) ו**תאריך** (ממולא אוטומטית). הטפסים החתומים נשמרים בנפרד מהנתונים האנונימיים ב-`data/consents/`, ויציאה ב-`ESC` מסיימת ללא שמירת נתונים.
1. הוראות ודוגמה, ואז **תרגול** של 10 פריטים עם משוב, בלי מוזיקה. אם הדיוק נמוך מ-70% אפשר לחזור על התרגול.
2. **רצף קבוע, זהה לכל הנבדקים:**
   1. מטלה (60 שניות) + מוזיקה מפחידה, עם נשימה רגילה (`SR`)
   2. מטלה (60 שניות) + מוזיקה שמחה, עם נשימה רגילה (`HR`)
   3. **40 שניות של נשימות מדיטטיביות**: עיגול מונחה, 4 שניות שאיפה ו-6 שניות נשיפה
   4. מטלה (60 שניות) + מוזיקה מפחידה, אחרי הנשימות (`SM`)
   5. מטלה (60 שניות) + מוזיקה שמחה, אחרי הנשימות (`HM`)
   - המטלה מתבצעת בקצב אישי: ספרה (1–9) מופיעה לשנייה ונעלמת, הנבדק מקליד את הסכום ולוחץ Enter, והספרה הבאה מופיעה אחרי 300ms. פריט שלא הושלם עד תום הזמן לא נספר.
   - אחרי כל מטלה יש **בדיקת מניפולציה** (אפשר לכבות): דירוג 1–9 של עד כמה המוזיקה שמחה או מפחידה, ושל תחושת הרוגע.

## תוצאות (`data/`)
- `<id>_<date>_trials.csv`: שורה לכל פריט, כולל תשובה, נכונות, `rt_ms` (מהופעת הספרה ועד Enter) ו-`first_key_rt_ms` (עד ההקשה הראשונה).
- `<id>_<date>_summary.csv`: לכל תנאי: מספר פריטים, **דיוק (%)** ו-**זמן תגובה ממוצע בתשובות נכונות (ms)**.
- `all_participants_wide.csv`: שורה אחת לכל נבדק (`acc_HM, rt_HM, ...`), מוכן ל-ANOVA במדידות חוזרות (2×2) ב-JASP או SPSS.

## הגדרות (בראש `experiment.py`)
`SHOW_CONSENT`, `RESEARCHER_CONTACT`, `SEQUENCE` (סדר השלבים), `BLOCK_DURATION`, `BREATHING_DURATION`, `INHALE_S`/`EXHALE_S`, `NUMBER_DURATION`, `N_PRACTICE`, `MANIPULATION_CHECK`, `FULLSCREEN` ועוד.

using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using TMPro;


public class CountdownTimer : MonoBehaviour
{
    public TMP_Text countdownText, periodText, increasingCountdownText;

    private float timer;

    public AudioSource horn_audio;

    public List<GameObject> redDots;

    public Button skipBreakButton;

    public Penalties HomePenalties, GuestPenalties;
    private List<Penalties.Penalty> homePenalties, guestPenalties;

    public List<TMP_Text> homePenaltiesText, homePenaltiesNumbersText;

    public List<Button> homePenaltiesButtons;

    public List<TMP_Text> guestPenaltiesText, guestPenaltiesNumbersText;

    public List<Button> guestPenaltiesButtons;

    private bool hasTimerReachedZero = false;

    public bool timeRunning = false;

    private List<Period> StandardPeriod4L = new List<Period>(){
        //new Period(5, 1, true), 
        new Period(20 * 60, 1, false), 
        new Period(5 * 60, 1, true), 
        new Period(20 * 60, 2, false)}; 

    private List<Period> GamePlan = new List<Period>();

    private int currentPeriod = 0;

    // Structure representing one period (or a break)
    public struct Period
    {
        public int seconds { get; }
        public int number { get; }
        public bool isBreak { get; }

        public bool isTimeOut {get; }

        public int originalLength {get; }

        public Period(int _seconds, int _number, bool _isBreak, bool _isTimeOut = false, int _originalLength = -1)
        {
            seconds = _seconds;
            number = _number;
            isBreak = _isBreak;
            isTimeOut = _isTimeOut;
            // If not specified, original length is the starting time
            // Necessary for partial periods after time outs
            originalLength = _originalLength != -1 ? _originalLength : _seconds;
        }
    } 


    void Start()
    {
        // Default program for 4th league
        if (GamePlan.Count == 0)
        {
            GamePlan = StandardPeriod4L;
        }

        // Get reference to the penalties lists
        if (HomePenalties != null)
        {
            homePenalties = HomePenalties.GetPenalties();
        }
        if (GuestPenalties != null)
        {
            guestPenalties = GuestPenalties.GetPenalties();
        }

        // Set initial values
        timer = GamePlan[currentPeriod].seconds * 1f; 
        UpdateTimerText();
        UpdatePeriodText();
        UpdatePenalties(0);
        UpdateButtons();

        timeRunning = false;
        hasTimerReachedZero = false;
    }

    void Update()
    {
        if (!hasTimerReachedZero && timeRunning)
        {
            float deltaTime = Time.deltaTime;
            timer -= deltaTime;

            // Update penalties (if it's not the break)
            if (!GamePlan[currentPeriod].isBreak)
            {
                UpdatePenalties(deltaTime);
            }

            // Update timer
            if (timer <= 0f)
            {
                timer = 0f;
                hasTimerReachedZero = true;
                // Do something when the timer reaches 0 (only one time)
                EndPeriod();
            }

            // Update the UI text
            UpdateTimerText();
        }

        if (Input.GetKeyDown(KeyCode.Space))
        {
            ToggleTimerRunning();
        }
    }

    // Used from buttons creating a new penalties
    //  Needed to show penalties added during breaks
    public void PrintPenalties()
    {
        UpdatePenalties(0);
    }

    private void UpdatePenalties(float deltaTime)
    {
        if (homePenalties != null)
        {
            // Decrease values
            for (int i = 0; i < homePenalties.Count; i++)
            {
                // Penalty is a mutable struct, so we need this trick
                //  since homePenalty[i] returns a copy of the actual object
                Penalties.Penalty tmp = homePenalties[i];
                tmp.time -= deltaTime;
                homePenalties[i] = tmp;

                if (tmp.time <= 0)
                {
                    homePenalties.Remove(homePenalties[i]);
                }
            }

            // Show 4 penalties
            for (int i = 0; i < 4; i++)
            {
                if (i < homePenalties.Count)
                {
                    float time = homePenalties[i].time;
                    int minutes = Mathf.FloorToInt(time / 60f);
                    int seconds = Mathf.CeilToInt(time % 60f);
                    if (seconds == 60)
                    {
                        seconds = 0;
                        minutes += 1;
                    }

                    // Display the time in XX:YY format
                    homePenaltiesText[i].text = string.Format("{0:00}:{1:00}", minutes, seconds);
                    homePenaltiesNumbersText[i].text = homePenalties[i].nb;

                    // Show the button to remove the penalty
                    homePenaltiesButtons[i].gameObject.SetActive(true);
                }
                else
                {
                    homePenaltiesText[i].text = "";
                    homePenaltiesNumbersText[i].text = "";

                    // Hide the button to remove the penalty
                    homePenaltiesButtons[i].gameObject.SetActive(false);
                }
            }
        }


        if (guestPenalties != null)
        {
            // Decrease values
            for (int i = 0; i < guestPenalties.Count; i++)
            {
                // Penalty is a mutable struct, so we need this trick
                //  since homePenalty[i] returns a copy of the actual object
                Penalties.Penalty tmp = guestPenalties[i];
                tmp.time -= deltaTime;
                guestPenalties[i] = tmp;

                if (tmp.time <= 0)
                {
                    guestPenalties.Remove(guestPenalties[i]);
                }
            }

            // Show 4 penalties
            for (int i = 0; i < 4; i++)
            {
                if (i < guestPenalties.Count)
                {
                    float time = guestPenalties[i].time;
                    int minutes = Mathf.FloorToInt(time / 60f);
                    int seconds = Mathf.CeilToInt(time % 60f);
                    if (seconds == 60)
                    {
                        seconds = 0;
                        minutes += 1;
                    }

                    // Display the time in XX:YY format
                    guestPenaltiesText[i].text = string.Format("{0:00}:{1:00}", minutes, seconds);
                    guestPenaltiesNumbersText[i].text = guestPenalties[i].nb;

                    // Show the button to remove the penalty
                    guestPenaltiesButtons[i].gameObject.SetActive(true);
                }
                else
                {
                    guestPenaltiesText[i].text = "";
                    guestPenaltiesNumbersText[i].text = "";

                    // Hide the button to remove the penalty
                    guestPenaltiesButtons[i].gameObject.SetActive(false);
                }
            }
        }
    }

    void UpdateTimerText()
    {
        // Calculate minutes and seconds
        //int minutes = Mathf.FloorToInt(timer / 60f);
        //int seconds = Mathf.FloorToInt(timer % 60f);

        // TODO find cleaner way
        int minutes = Mathf.FloorToInt(timer / 60f);
        int seconds = Mathf.CeilToInt(timer % 60f);
        if (seconds == 60)
        {
            seconds = 0;
            minutes += 1;
        }

        // Display the timer in XX:YY format
        countdownText.text = string.Format("{0:00}:{1:00}", minutes, seconds);

        // Update inverted time
        if (!GamePlan[currentPeriod].isBreak){
            // int maxMinutes = (int) (GamePlan[currentPeriod].seconds / 60f); // After timeout, this will be wrong
            int maxMinutes = (int) (GamePlan[currentPeriod].originalLength / 60f);

            int upMinutes = maxMinutes - minutes - 1;
            int upSeconds = 60 - seconds;
            if (seconds == 0)
            {
                upSeconds = 0;
                upMinutes += 1;
            }
        
            increasingCountdownText.text = string.Format("{0:00}:{1:00}", upMinutes, upSeconds);
        }
    }

    void UpdatePeriodText()
    {
        if (periodText != null)
        {
            if (GamePlan[currentPeriod].isBreak)
            {
                if (GamePlan[currentPeriod].isTimeOut)
                {
                    periodText.text = "Time Out";
                }
                else
                {
                    periodText.text = "break";
                }
            }
            else
            {
                periodText.text = "" + GamePlan[currentPeriod].number;
            }
        }
    }

    void EndPeriod(bool playHorn = true)
    {
        // Play sirene sound
        if (playHorn){PlayHorn();}

        // Code to execute when the timer reaches 0
        Debug.Log("End of period/break");

        if (GamePlan.Count > currentPeriod + 1)
        {
            // Go to next period
            currentPeriod = currentPeriod + 1;
            
            // Get infos on next period
            Period nextPeriod = GamePlan[currentPeriod];

            // If it is a break and not a TimeOut, run immediately. Otherwise not.
            hasTimerReachedZero = false;
            timeRunning = nextPeriod.isBreak && !nextPeriod.isTimeOut;

            // Set new counter
            timer = nextPeriod.seconds * 1f;
            UpdateTimerText();
            UpdatePeriodText();
            UpdateRedDots();
            UpdateButtons();
        }
    }

    public void SetTimeOut()
    {
        if (GamePlan[currentPeriod].isBreak)
        {
            return; // Time out not possible during a break or another time out
        }

        // Get info of current period
        int remaining_time = Mathf.FloorToInt(timer); // TODO use float for Period obj
        int period_num = GamePlan[currentPeriod].number;
        bool is_break = false; // Time out during break not allowed
        bool is_time_out = false; // Time out during time out not allowed
        int original_length = GamePlan[currentPeriod].originalLength;

        Period next_period = new Period(remaining_time, period_num, is_break, is_time_out, original_length);
        Period time_out_period = new Period(30, 0, true, true);

        // Add the rest of the current period just after the current one
        GamePlan.Insert(currentPeriod + 1, next_period);
        // Add the time out period just after the current one, i.e. just before the rest of it
        GamePlan.Insert(currentPeriod + 1, time_out_period);

        foreach (Period p in GamePlan)
        {
            Debug.Log("" + p.seconds + " - " + p.number + " - " + p.isBreak + " - " + p.isTimeOut);
        }
        EndPeriod(false);

//        Debug.Log(remaining_time);
//        Debug.Log("Time out");
    }

    public void ManuallyEndBreak()
    {
        // Allow to manually end break (function to be attached to a button)
        // Also works for time outs
        if (GamePlan[currentPeriod].isBreak)
        {
            EndPeriod();
        }
    }

    public void ToggleTimerRunning()
    {
        timeRunning = !timeRunning;

        UpdateRedDots();
    }

    public void UpdateRedDots()
    {
        if (redDots != null)
        {
            // Activate/deactivate dots showing when time is paused
            redDots.ForEach(i => i.SetActive(!timeRunning));
        }
    }

    public void UpdateButtons()
    {
        if (skipBreakButton != null)
        {
            skipBreakButton.interactable = GamePlan[currentPeriod].isBreak;
            //skipBreakButton.gameObject.SetActive(GamePlan[currentPeriod].isBreak);
            Debug.Log(skipBreakButton.enabled);
        }
    }

    public void PlayHorn()
    {
        if (!horn_audio.isPlaying)
        {
            horn_audio.Play();
        }
    }
}

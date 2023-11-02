using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using TMPro;


public class CountdownTimer : MonoBehaviour
{
    public TMP_Text countdownText, periodText;
    private float timer;

    public AudioSource horn_audio;

    public List<GameObject> redDots;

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
        new Period(20, 1, false), 
        new Period(5, 1, true), 
        new Period(20, 2, false)}; 

    private List<Period> GamePlan = new List<Period>();

    private int currentPeriod = 0;

    // Structure representing one period (or a break)
    public struct Period
    {
        public int minutes { get; }
        public int number { get; }
        public bool isBreak { get; }

        public Period(int _minutes, int _number, bool _isBreak)
        {
            minutes = _minutes;
            number = _number;
            isBreak = _isBreak;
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
        timer = GamePlan[currentPeriod].minutes * 60f; 
        UpdateTimerText();
        UpdatePeriodText();
        UpdatePenalties(0);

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

            // Show 3 penalties
            for (int i = 0; i < 3; i++)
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

            // Show 3 penalties
            for (int i = 0; i < 3; i++)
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
    }

    void UpdatePeriodText()
    {
        if (periodText != null)
        {
            if (GamePlan[currentPeriod].isBreak)
            {
                periodText.text = "break";
            }
            else
            {
                periodText.text = "" + GamePlan[currentPeriod].number;
            }
        }
    }

    void EndPeriod()
    {
        // Play sirene sound
        PlayHorn();

        // Code to execute when the timer reaches 0
        Debug.Log("End of period/break");

        if (GamePlan.Count > currentPeriod + 1)
        {
            // Go to next period
            currentPeriod = currentPeriod + 1;
            
            // Get infos on next period
            Period nextPeriod = GamePlan[currentPeriod];

            // If it is a break, run immediately. Otherwise not.
            hasTimerReachedZero = false;
            timeRunning = nextPeriod.isBreak;

            // Set new counter
            timer = nextPeriod.minutes * 60f;
            UpdateTimerText();
            UpdatePeriodText();
            UpdateRedDots();
        }
    }

    public void ManuallyEndBreak()
    {
        // Allow to manually end break (function to be attached to a button)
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

    public void PlayHorn()
    {
        if (!horn_audio.isPlaying)
        {
            horn_audio.Play();
        }
    }
}

using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using TMPro;

public class CountdownTimer : MonoBehaviour
{
    public TMP_Text countdownText, periodText;
    private float timer;

    public List<GameObject> redDots;

    private bool hasTimerReachedZero = false;

    public bool timeRunning = false;

    private List<Period> StandardPeriod4L = new List<Period>(){
        new Period(5, 1, true), 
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

        timer = GamePlan[currentPeriod].minutes * 60f; 
        UpdateTimerText();
        UpdatePeriodText();

        timeRunning = false;
    }

    void Update()
    {
        if (!hasTimerReachedZero && timeRunning)
        {
            timer -= Time.deltaTime;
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
        //
        //
        // TODO play sirene sound
        // 
        //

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
}

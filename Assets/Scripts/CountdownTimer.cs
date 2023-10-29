using UnityEngine;
using TMPro;

public class CountdownTimer : MonoBehaviour
{
    public TMP_Text countdownText;
    public float totalTime = 120f; // Total time in seconds (2 minutes)
    private float timer;

    private bool hasTimerReachedZero = false;

    public bool timeRunning = true;

    void Start()
    {
        timer = totalTime;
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
                DoSomething();
            }

            // Update the UI text
            UpdateTimerText();
        }
    }

    void UpdateTimerText()
    {
        // Calculate minutes and seconds
        int minutes = Mathf.FloorToInt(timer / 60f);
        int seconds = Mathf.FloorToInt(timer % 60f);

        // Display the timer in XX:YY format
        countdownText.text = string.Format("{0:00}:{1:00}", minutes, seconds);
    }

    void DoSomething()
    {
        // Code to execute when the timer reaches 0 (only one time)
        Debug.Log("Timer has reached 0!");
    }
}

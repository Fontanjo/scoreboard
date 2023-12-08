using UnityEngine.SceneManagement;
using UnityEngine;
using TMPro;

public class GameStarter : MonoBehaviour
{
    public TMP_InputField homeTeam, guestTeam;

    
    void Update()
    {
        if (Input.GetKeyDown(KeyCode.Return))
        {
            Debug.Log("Return key was pressed.");
            StartGame();
        }
    }


    public void StartGame()
    {

        string homeTeamName = "Home";
        if (homeTeam.text != "")
        {
            homeTeamName = homeTeam.text;
        }

        PlayerPrefs.SetString("homeTeam", homeTeamName);


        string guestTeamName = "Guest";
        if (guestTeam.text != "")
        {
            guestTeamName = guestTeam.text;
        }

        PlayerPrefs.SetString("guestTeam", guestTeamName);

        SceneManager.LoadScene("Console");
    }
}

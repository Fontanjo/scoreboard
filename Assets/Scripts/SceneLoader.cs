using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using TMPro;

public class SceneLoader : MonoBehaviour
{
    public TMP_Text homeTeamName, guestTeamName;

    public Texture2D cursorTexture;
    public CursorMode cursorMode = CursorMode.Auto;
    public Vector2 hotSpot = Vector2.zero;

    void Start()
    {
        homeTeamName.text = PlayerPrefs.GetString("homeTeam");

        guestTeamName.text = PlayerPrefs.GetString("guestTeam");

        Application.runInBackground = true;

        // Center the cursor
        hotSpot = new Vector2(cursorTexture.width / 2f, cursorTexture.height / 2f);

        Cursor.SetCursor(cursorTexture, hotSpot, cursorMode);
    }
}

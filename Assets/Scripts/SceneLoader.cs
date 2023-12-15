using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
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

        if (cursorTexture != null)
        {
            int w = 32;
            int h = 32;

            // Copy the target size from an object
            // if (cursorTargetSize != null){
            //     w = (int) cursorTargetSize.GetComponent<RectTransform>().rect.width;
            //     h = (int) cursorTargetSize.GetComponent<RectTransform>().rect.height;
            // }

            cursorTexture = Resize(cursorTexture, w, h);
            // Center the cursor
            hotSpot = new Vector2(cursorTexture.width / 2f, cursorTexture.height / 2f);
            
            Cursor.SetCursor(cursorTexture, hotSpot, cursorMode);
        }

    }

    Texture2D Resize(Texture2D texture2D, int targetX, int targetY)
    {
        RenderTexture rt=new RenderTexture(targetX, targetY, 24);
        RenderTexture.active = rt;
        Graphics.Blit(texture2D,rt);
        Texture2D result=new Texture2D(targetX,targetY);
        result.ReadPixels(new Rect(0,0,targetX,targetY),0,0);
        result.Apply();
        return result;
    }
}

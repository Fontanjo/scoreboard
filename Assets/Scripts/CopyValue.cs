using UnityEngine;
using TMPro;

public class CopyValue : MonoBehaviour
{
    public TMP_Text referenceText;
    
    TMP_Text textArea;

    void Start()
    {
        textArea = gameObject.GetComponent<TMP_Text>();
    }

    // Update is called once per frame
    void Update()
    {
        if (textArea != null && referenceText != null) 
        {
            textArea.text = referenceText.text;
        }
    }
}

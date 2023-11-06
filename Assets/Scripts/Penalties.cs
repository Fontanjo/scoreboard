using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using TMPro;

public class Penalties : MonoBehaviour
{

    private List<Penalty> penalties = new List<Penalty>();
    public TMP_InputField p_nb, p_time;
    
    
    public struct Penalty
    {
        public string nb { get; }
        public float time;

        public Penalty(string _nb, float _time)
        {
            nb = _nb;
            time = _time;
        }

        public void DecreaseTime(float deltaTime)
        {
            time -= deltaTime;
        }
    } 

    public void AddNewPenalty()
    {
        if (penalties.Count >= 4)
        {
            Debug.Log("Can not add more then 4 penalties at the same time for each team");
            return;
        }
        
        int time, nb_time;
        string nb;

        int.TryParse(p_time.text, out time);
        int.TryParse(p_nb.text, out nb_time);

        if (time == 0)
        {
            time = 120;
        }

        // For a correct computation later on, we need floats
        //  However we force input to be a full number, thus parse to int
        float f_time = 0f + time;

        if (nb_time == 0)
        {
            nb = "";
        }
        else
        { 
            nb = "" + nb_time;
        }
        
        // Add penalty to list
        penalties.Add(new Penalty(nb, f_time));

        // Reset text fields
        p_nb.text = "";
        p_time.text = "";
    }

    public void RemovePenalty0()
    {
        if (penalties.Count >= 1)
        {
            penalties.RemoveAt(0);
        }
    }

    public void RemovePenalty1()
    {
        if (penalties.Count >= 2)
        {
            penalties.RemoveAt(1);
        }
    }

    public void RemovePenalty2()
    {
        if (penalties.Count >= 3)
        {
            penalties.RemoveAt(2);
        }
    }

    public void RemovePenalty3()
    {
        if (penalties.Count >= 4)
        {
            penalties.RemoveAt(3);
        }
    }

    public List<Penalty> GetPenalties()
    {
        return penalties;
    }
}

This is a parent folder for separte stand-alone python applications. 
It is meant to be cloned elsewhere, then each module run independently.
To make this happen, clone this repo, then in terminal navigate to the 
repo folder, then into a module (like concussion_trend). Once there
do

python -m venv venv
source venv/bin/activate
pip install -r requriements.txt

Then in your IDE, let it know what your enviornment is, then run the main.py
or other .py function.

Changes to the code should be pushed back to main. You are welcome to fork
any module.

Property of MindRhythm, Inc.


"""Serves the local SentinelIR CTF website."""

from flask import Flask, render_template


app = Flask(__name__)


@app.get("/")
def home() -> str:
    """
    Renders the CTF home page.

    Returns:
        str: _description_
    """

    return render_template("home.html")

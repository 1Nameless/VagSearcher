#!/bin/sh

chars=`cat missing_chars`

./main.py -d good -u good --notify $chars
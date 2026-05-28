# =========================================================
# SCHNEIDER A44 - OFFICIAL VOLTAGE DROP TABLES
# Values: % voltage drop for 100 m
# Conditions: 400 V / 50 Hz / three-phase
# Source: Schneider A44 table integrated from structured source
# =========================================================

A44_UNIT = '% pour 100m'
A44_CONDITIONS = '400V/50Hz triphase'

A44_SECTIONS_CU = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300]
A44_SECTIONS_AL = [10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300]

A44_COS085_CU = {'1': [0.5, 0.4, None, None, None, None, None, None, None, None, None, None, None, None, None, None],
 '10': [5.2, 3.2, 2.0, 1.4, 0.8, 0.5, None, None, None, None, None, None, None, None, None, None],
 '100': [None, None, None, None, 8.0, 5.0, 3.3, 2.4, 1.7, 1.3, 1.0, 0.8, 0.7, 0.65, None, None],
 '125': [None, None, None, None, None, 6.3, 4.1, 3.0, 2.2, 1.6, 1.3, 1.0, 0.9, 0.8, 0.6, None],
 '16': [8.4, 5.0, 3.2, 2.2, 1.3, 0.8, 0.5, None, None, None, None, None, None, None, None, None],
 '160': [None, None, None, None, None, 8.0, 5.3, 3.9, 2.8, 2.1, 1.6, 1.3, 1.1, 1.0, 0.8, 0.65],
 '2': [1.1, 0.6, 0.4, None, None, None, None, None, None, None, None, None, None, None, None, None],
 '20': [None, 6.3, 4.0, 2.6, 1.6, 1.0, 0.6, None, None, None, None, None, None, None, None, None],
 '200': [None, None, None, None, None, None, 6.6, 4.9, 3.5, 2.6, 2.0, 1.6, 1.4, 1.3, 1.0, 0.8],
 '25': [None, 7.9, 5.0, 3.3, 2.0, 1.3, 0.8, 0.6, None, None, None, None, None, None, None, None],
 '250': [None, None, None, None, None, None, 8.2, 6.1, 4.4, 3.3, 2.5, 2.0, 1.7, 1.6, 1.3, 1.0],
 '3': [1.5, 1.0, 0.6, 0.4, None, None, None, None, None, None, None, None, None, None, None, None],
 '32': [None, None, 6.3, 4.2, 2.6, 1.6, 1.1, 0.8, 0.5, None, None, None, None, None, None, None],
 '320': [None, None, None, None, None, None, None, 7.8, 5.6, 4.2, 3.2, 2.6, 2.2, 2.1, 1.6, 1.3],
 '40': [None, None, 7.9, 5.3, 3.2, 2.1, 1.4, 1.0, 0.7, 0.5, None, None, None, None, None, None],
 '400': [None, None, None, None, None, None, None, None, 7.0, 5.3, 4.0, 3.3, 2.8, 2.6, 2.0, 1.6],
 '5': [2.6, 1.6, 1.0, 0.6, 0.4, None, None, None, None, None, None, None, None, None, None, None],
 '50': [None, None, None, 6.7, 4.1, 2.5, 1.6, 1.2, 0.9, 0.6, 0.5, None, None, None, None, None],
 '500': [None, None, None, None, None, None, None, None, None, 6.6, 5.0, 4.1, 3.5, 3.2, 2.5, 2.0],
 '63': [None, None, None, 8.4, 5.0, 3.2, 2.1, 1.5, 1.1, 0.8, 0.6, None, None, None, None, None],
 '70': [None, None, None, None, 5.6, 3.5, 2.3, 1.7, 1.3, 0.9, 0.7, 0.5, None, None, None, None],
 '80': [None, None, None, None, 6.4, 4.1, 2.6, 1.9, 1.4, 1.0, 0.8, 0.6, 0.5, None, None, None]}
A44_COS085_AL = {'10': [1.3, 0.8, 0.5, None, None, None, None, None, None, None, None, None],
 '100': [None, None, 5.2, 3.8, 2.7, 2.0, 1.5, 1.3, 1.0, 0.85, None, None],
 '125': [None, None, 6.5, 4.7, 3.3, 2.4, 1.9, 1.5, 1.3, 1.2, 0.95, None],
 '16': [2.1, 1.3, 0.8, 0.6, None, None, None, None, None, None, None, None],
 '160': [None, None, None, 6.0, 4.3, 3.2, 2.4, 2.0, 1.6, 1.52, 1.2, 1.0],
 '20': [2.5, 1.6, 1.1, 0.7, 0.5, None, None, None, None, None, None, None],
 '200': [None, None, None, None, 5.6, 4.0, 3.0, 2.4, 2.0, 1.9, 1.53, 1.3],
 '25': [3.2, 2.0, 1.3, 0.9, 0.6, 0.5, None, None, None, None, None, None],
 '250': [None, None, None, None, 6.8, 5.0, 3.8, 3.1, 2.5, 2.4, 1.9, 1.6],
 '3': [0.4, None, None, None, None, None, None, None, None, None, None, None],
 '32': [4.1, 2.6, 1.6, 1.2, 0.9, 0.6, 0.5, None, None, None, None, None],
 '320': [None, None, None, None, None, 6.3, 4.8, 3.9, 3.2, 3.0, 2.5, 2.1],
 '40': [5.1, 3.2, 2.1, 1.5, 1.1, 0.8, 0.6, 0.5, None, None, None, None],
 '400': [None, None, None, None, None, None, 5.9, 4.9, 4.1, 3.8, 3.0, 2.6],
 '5': [0.6, 0.4, None, None, None, None, None, None, None, None, None, None],
 '50': [6.4, 4.1, 2.6, 1.9, 1.4, 1.0, 0.7, 0.6, 0.5, None, None, None],
 '500': [None, None, None, None, None, None, None, 6.1, 5.0, 4.7, 3.8, 3.3],
 '63': [8.0, 5.0, 3.2, 2.3, 1.7, 1.3, 0.9, 0.8, 0.6, None, None, None],
 '70': [None, 5.6, 3.6, 2.6, 1.9, 1.4, 1.1, 0.8, 0.7, None, None, None],
 '80': [None, 6.4, 4.1, 3.0, 2.2, 1.5, 1.2, 1.0, 0.8, None, None, None]}

A44_COS1_CU = {'1': [0.6, 0.4, None, None, None, None, None, None, None, None, None, None, None, None, None, None],
 '10': [6.1, 3.7, 2.3, 1.5, 0.9, 0.5, None, None, None, None, None, None, None, None, None, None],
 '100': [None, None, None, None, 9.3, 5.8, 3.7, 2.6, 1.9, 1.4, 1.0, 0.8, 0.7, 0.6, None, None],
 '125': [None, None, None, None, None, 7.2, 4.6, 3.3, 2.3, 1.6, 1.2, 1.0, 0.8, 0.7, 0.6, None],
 '16': [10.7, 5.9, 3.7, 2.4, 1.4, 0.9, 0.6, None, None, None, None, None, None, None, None, None],
 '160': [None, None, None, None, None, None, 5.9, 4.2, 3.0, 2.1, 1.5, 1.3, 1.2, 1.0, 0.8, 0.6],
 '2': [1.3, 0.7, 0.5, None, None, None, None, None, None, None, None, None, None, None, None, None],
 '20': [None, 7.4, 4.6, 3.1, 1.9, 1.2, 0.7, None, None, None, None, None, None, None, None, None],
 '200': [None, None, None, None, None, None, 7.4, 5.3, 3.7, 2.6, 2.0, 1.5, 1.4, 1.3, 1.0, 0.8],
 '25': [None, 9.3, 5.8, 3.9, 2.3, 1.4, 0.9, 0.6, None, None, None, None, None, None, None, None],
 '250': [None, None, None, None, None, None, None, 6.7, 4.6, 3.3, 2.4, 1.9, 1.7, 1.4, 1.2, 0.9],
 '3': [1.9, 1.1, 0.7, 0.5, None, None, None, None, None, None, None, None, None, None, None, None],
 '32': [None, None, 7.4, 5.0, 3.0, 1.9, 1.2, 0.8, 0.6, None, None, None, None, None, None, None],
 '320': [None, None, None, None, None, None, None, None, 5.9, 4.2, 3.2, 2.4, 2.3, 1.9, 1.5, 1.2],
 '40': [None, None, 9.3, 6.1, 3.7, 2.3, 1.4, 1.1, 0.7, 0.5, None, None, None, None, None, None],
 '400': [None, None, None, None, None, None, None, None, 7.4, 5.3, 3.9, 3.1, 2.8, 2.3, 1.9, 1.4],
 '5': [3.1, 1.9, 1.2, 0.8, 0.5, None, None, None, None, None, None, None, None, None, None, None],
 '50': [None, None, None, 7.7, 4.6, 2.9, 1.9, 1.4, 0.9, 0.6, 0.5, None, None, None, None, None],
 '500': [None, None, None, None, None, None, None, None, None, 6.7, 4.9, 3.9, 3.5, 3.0, 2.5, 1.9],
 '63': [None, None, None, 9.7, 5.9, 3.6, 2.3, 1.6, 1.2, 0.8, 0.6, None, None, None, None, None],
 '70': [None, None, None, None, 6.5, 4.1, 2.6, 1.9, 1.3, 0.9, 0.7, 0.5, None, None, None, None],
 '80': [None, None, None, None, 7.4, 4.6, 3.0, 2.1, 1.4, 1.1, 0.8, 0.6, 0.5, None, None, None]}
A44_COS1_AL = {'10': [1.4, 0.9, 0.6, None, None, None, None, None, None, None, None, None],
 '100': [None, None, 5.9, 4.2, 3.0, 2.1, 1.5, 1.3, 1.2, 1.0, 0.8, 0.6],
 '125': [None, None, 7.4, 5.3, 3.7, 2.6, 2.0, 1.5, 1.4, 1.3, 1.0, 0.8],
 '16': [2.3, 1.4, 1.0, 0.7, None, None, None, None, None, None, None, None],
 '160': [None, None, None, 6.8, 4.8, 3.4, 2.5, 2.0, 1.8, 1.6, 1.3, 1.1],
 '20': [3.0, 1.9, 1.2, 0.8, 0.6, None, None, None, None, None, None, None],
 '200': [None, None, None, None, 5.9, 4.2, 3.2, 2.4, 2.3, 2.0, 1.6, 1.4],
 '25': [3.7, 2.3, 1.4, 1.1, 0.7, 0.5, None, None, None, None, None, None],
 '250': [None, None, None, None, 7.4, 5.3, 3.9, 3.1, 2.8, 2.5, 2.0, 1.6],
 '3': [0.5, None, None, None, None, None, None, None, None, None, None, None],
 '32': [4.8, 3.0, 1.9, 1.4, 1.0, 0.7, 0.5, None, None, None, None, None],
 '320': [None, None, None, None, None, 6.8, 5.0, 4.0, 3.6, 3.2, 2.5, 2.0],
 '40': [5.9, 3.7, 2.3, 1.7, 1.2, 0.8, 0.6, 0.5, None, None, None, None],
 '400': [None, None, None, None, None, None, 6.2, 5.0, 4.5, 4.0, 3.2, 2.7],
 '5': [0.7, 0.5, None, None, None, None, None, None, None, None, None, None],
 '50': [7.4, 4.6, 3.0, 2.1, 1.4, 1.1, 0.8, 0.6, 0.5, None, None, None],
 '500': [None, None, None, None, None, None, 7.7, 6.1, 5.7, 5.0, 4.0, 3.3],
 '63': [9.0, 5.9, 3.7, 2.7, 1.9, 1.4, 1.0, 0.8, 0.7, 0.6, None, None],
 '70': [None, 6.5, 4.1, 3.0, 2.1, 1.4, 1.1, 0.9, 0.8, 0.7, None, None],
 '80': [None, 7.4, 4.8, 3.4, 2.3, 1.7, 1.3, 1.0, 0.9, 0.8, 0.6, None]}

A44_NOTES = ['Pour un réseau triphasé 230 V, multiplier ces valeurs par √3 = 1,73.', 'Pour un réseau monophasé 230 V, multiplier ces valeurs par 2.']


# Bank-statement-pdf-to-csv
Are you struggling with manual, tedious, time consuming data entry of bank statements? Look no further than the **Bank-statement-pdf-to-csv** (I know its a long name but it does the job). The program currently only supports Canadian Scotiabank statements, but, expect other banks from all over the world in future versions.

### Supported formats;
#### 1. Chequing statement
* Date, Description, Withdrawals/Debits, Deposits/Credits, Balance

## Installation
Ensure you have your virutal environment set up and activated for your dependencies to be smoothly installed.
### Ubuntu

```
python -m pip install -r requirements.txt
python Scotiabank.py <file/folder name> 
```

OR
If you'd like to specify the csv file where the data will be written.

```
python Scotiabank.py <file/folder name> <output csv file>
```

Works with Python 3.11+

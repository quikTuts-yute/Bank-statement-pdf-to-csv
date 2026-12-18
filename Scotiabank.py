import pdfplumber
import csv
import sys
from pathlib import Path 
import re 

def main():
	match sys.argv:
		case [_, input_file] if input_file:
			path = Path(input_file)
			
			if path.is_file(): # Extract data from a single file	
				print(f"\n{path}")	
				extract_data(path)
			
			elif path.is_dir(): # Extract data from a folder
				for pdf_file in path.glob("*.pdf"):
					print(f"\n{pdf_file}")	
					extract_data(pdf_file)
			else: 
				print("The file/folder either does not exists or is not a normal.")

		case [_, input_file, output_file] if input_file:
			pathIn = Path(input_file)
			pathOut = Path(output_file)

			if pathIn.is_file(): # Extract data from a single file	
				print(f"\n{pathIn}")	
				extract_data(pathIn, pathOut)
			
			elif pathIn.is_dir(): # Extract data from a folder
				for pdf_file in pathIn.glob("*.pdf"):
					print(f"\n{pdf_file}")	
					extract_data(pdf_file, pathOut)
			else: 
				print("The file/folder either does not exists or is not a normal.")
			
		case _:
			raise SyntaxError("Check README for proper usage.")		

#--------------------------------------------------------------------------------------------
def extract_data(input_file: str, output_file="statement.csv") -> list[tuple[float, float]]:
	"""
	Purpose: extract the table data of each page in the pdf.
	Parameters: input_file represents the path to the file that'll have its table data extracted
				output_file represents the path to the file that'll store the extracted table data
	Return: a list of 2-tuples that represent the (actual withdrawals, actual deposits) after table extraction immediately followed by the
			(expected withdrawals, expected deposits). For ex;
			values = [
						(43221.99, 12234.22), (43221.99, 12234.22),
						(8122.11, 9221.89), (8122.11, 9221.89),
					 ]
			
			Note: the actual data 2-tuple(s) has an even index (0, 2, 4,...) while the expected data 2-tuple(s) has an odd index (1, 3, 5,...).
			This output is used in a test file to check whether the actual data extracted from the table matches the expected data 
			indicated in the "Account Summary" section of a statement. Thus, if an actual 2-tuple is different from an expected 2-tuple, there's 
			something wrong with the table data extraction 	
	"""

	actual_deposits, actual_withdrawals = 0, 0
	data_to_write, values = [], []	
	
	pattern = re.compile(
		r"""
		\bAccount[ ]Summary\b .* \n		# heading line
		.* \n							# column header line
		[^\n$]* \$ 						# skip to first dollar sign
		([\d,]+ (?:\.\d{2})?) 			# group 1: total withdrawals/debits 
		[^\n$]* \$						# skip to second dollar sign
		([\d,]+ (?:\.\d{2})?)			# group 2: total deposits/credits
		""",
		re.IGNORECASE | re.VERBOSE,
	)

	with pdfplumber.open(input_file) as pdf:
		for n, page in enumerate(pdf.pages):	
			x_coords, y_coords = _find_explicit_coords(page)
			if (len(x_coords) > 0 and len(y_coords) > 0):	
				table_settings = {
					"vertical_strategy": "explicit",
					"explicit_vertical_lines": x_coords,	
					"horizontal_strategy": "explicit",
					"explicit_horizontal_lines": y_coords	
				}	
				
				table = page.extract_table(table_settings)	
				
				tmp = []
				
				for row in table: 
					ind0 = row[0].strip().replace('/', '')
					ind1 = row[1].strip().replace(' ', '')
					if (ind0.isdigit() and not(ind1 == "BALANCEFORWARD")) :
						tmp = row.copy()
						tmp.pop()
						tmp[1] = tmp[1].replace('\n', ' ')
						data_to_write.append(tmp)
					
						if (row[2] != ''):
							string = row[2].replace(',', '')	
							actual_withdrawals += float(string)
						elif (row[3] != ''):
							string = row[3].replace(',', '')	
							actual_deposits += float(string)
				
								
				# Check for account summary on the page 
				expected_data = _expected_output(pattern, page)
				if expected_data != (0, 0):
					values.append(expected_data)		
				elif (expected_data == (0, 0)) and (n == len(pdf.pages) - 1):
					values.append((round(actual_withdrawals, 2), round(actual_deposits, 2)))	
	

	# Write data to csv file
	_write_to_csv(data_to_write, output_file)
	
	return values 

#--------------------------------------------------------------------------------------------
def _find_explicit_coords(page: pdfplumber.page) -> tuple[list[float], list[float]]:
	"""
	Purpose: determines the coordinates of the column and row lines that'll form a table. 
	Parameters: `page` is a pdfplumber.Page object that reprsents a single page in the pdf. 
	Return:  a tuple of lists of the coords that will form the table. 
	Note: I use the `draw_rects` method to find the x and y coords of the rect objs and apply them to 
		  table settings in extract_table function for creation of the table. However, the rect objs do not 
		  apply to all the important data, which is why `draw_lines` method also came in handy. The combination of 
		  the two makes finding the desired coords possible.
	"""
	image = page.to_image(resolution=300)
		
	x_coords = []
	# Adding the x-coordinates responsible for seperating the columns. 
	for i, rect in enumerate(page.rects):
		if (i == 0):
			x_coords.append(rect["x0"])
			x_coords.append(rect["x1"])
		else:
			x_coords.append(rect["x1"])

		if (i == 4): # Only want the first five rect objects because the rest have repeated values.
			break
	
	if (len(x_coords) > 0):
		image.draw_vlines(x_coords, stroke="green", stroke_width=3)		

	y_coords = []
	# Adding the y-coordinates responsible for seperating the rows. 
	for i, line in enumerate(page.lines):
		# Since `top` and `bottom` are the same for a line, just append `top`.	
		y_coords.append(line["top"])	


	# Adding the y-coordinates of each rectangles top and bottom coords to the y_coords list.
	for i, rect in enumerate(page.rects):
		#Use `top` instead of `y1` because we care about distance from top of the page and not from the bottom. 
		#Trust me, its different unless its half way through the page, then they're the same distance. 
		if (i == 0): 
			y_coords.append(rect["top"])
			y_coords.append(rect["bottom"])
		elif (i > 0 and prev_rect["top"] != rect["top"]): 	
			y_coords.append(rect["top"])	
			y_coords.append(rect["bottom"])	
		prev_rect = rect	

	if (len(y_coords) > 0):
		image.draw_hlines(y_coords, stroke="green", stroke_width=3)	
	
	return x_coords, y_coords	

#--------------------------------------------------------------------------------------------
def _write_to_csv(table_data: list, csv_file="statement.csv") -> None:
	"""
	Purpose: writes the data derived from a pdf page into the specified csv file
	Parameters: `csv_file` is the name of the csv file where the derived data is written. Its default is "out.csv"
				`table_data` is the data to be written 
	Return: no return 
	"""
	with open(csv_file, mode= 'a', newline="",  encoding="utf-8") as file: 
		writer = csv.writer(file)
		
		if _isEmpty(csv_file): 
			writer.writerow(["Date", "Description", "Withdrawals", "Deposits"])
		
		writer.writerows(table_data)

	# Sort the csv file after writing it
	_sort_output(csv_file)

#--------------------------------------------------------------------------------------------
def _isEmpty(csv_file: str) -> bool:
	"""
	Purpose: utilized in _write_to_csv ftn. to ensure not to add more than one header in the csv.
	Parameters: `csv_file` is the csv file this ftn. checks
	Return: True if there's already a header in the csv file and False otherwise
	"""
	return Path(csv_file).stat().st_size == 0	

#--------------------------------------------------------------------------------------------
def _expected_output(pattern: re.Pattern, page: pdfplumber.page) -> tuple[float, float]:
	"""
	Purpose: extract the expected withdrawals and deposits in the "Account Summmary" section of the bank statement for a specific month
	Parameters: `pattern` is the object that has the specific layout where expected withdrawals and deposits of a statement can be found.
				`page` is a pdfplumber.Page object that reprsents a single page in the pdf. 
	Return: a 2-tuple of floats that represents the total withdrawals and deposits
			Beware that a return (0, 0) means that there was no amount summary found on the page 
	Shout out to Claude AI and DuckDuckGo assistant for explaining how regex works.
	"""	
	
	match = pattern.search(page.extract_text())

	if match:
		withdrawals, deposits = match.groups()
		print("Withdrawals:", withdrawals)	
		print("Deposits:", deposits)	
		return float(withdrawals.replace(",", "")), float(deposits.replace(",", ""))
	else: 
		return 0, 0 # No match found

#--------------------------------------------------------------------------------------------
def _sort_output(csv_file: str) -> None:
	"""
	Purpose: sort the csv file in ascending order of dates
	Parameters: `csv_file` is the file that'll have its data sorted
	Return: no return
	"""
	
	with open(csv_file, newline="", mode="r", encoding="utf-8") as file:
		reader = csv.reader(file)
		next(reader, None) # Skip header line	
		data = list(reader)
		
		# Convert US date format (MM/DD/YYYY) to ISO 8601 format (YYYY/MM/DD)	
		for i, row in enumerate(data):	
			tmp = row[0].split('/')
			if len(tmp[0]) == 2 and len(tmp[2]) == 4: 	
				tmp[0], tmp[1], tmp[2] = tmp[2], tmp[0], tmp[1]
				row[0] = tmp[0] + '/' + tmp[1] + '/' + tmp[2]
	
	# Sort the data from the csv file
	data.sort(key=lambda row: row[0]) 
	
	# Write the sorted data back into the csv file 
	with open(csv_file, mode= 'w', newline="",  encoding="utf-8") as file: 
		writer = csv.writer(file)
		
		if _isEmpty(csv_file): 
			writer.writerow(["Date", "Description", "Withdrawals", "Deposits"])
		
		writer.writerows(data)
	
#--------------------------------------------------------------------------------------------
if __name__ == "__main__":
	main()

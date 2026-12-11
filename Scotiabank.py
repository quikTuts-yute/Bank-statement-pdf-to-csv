import pdfplumber
import csv
import sys
from pathlib import Path

def main():
	if (len(sys.argv) > 1): 
		path = Path(sys.argv[1])
		if path.is_file(): # Extract data from a single file	
			print(f"\n{pdf_file}")	
			extract_data(sys.argv[1])
		
		elif path.is_dir(): # Extract data from a folder
			for pdf_file in path.glob("*.pdf"):
				print(f"\n{pdf_file}")	
				extract_data(pdf_file)
		else: 
			print("The file/folder either does not exists or is not a normal.")
	else: 
		# This check will not be necessary when you add a function that accepts user input in a more layman way.
		print("Error: Please look at `README` file to properly use script.")
		return None

#--------------------------------------------------------------------------------------------
def extract_data(input_file: str, output_file= "statement.csv"):
	total_withdrawals = 0
	total_deposits = 0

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
				
				data_to_write = []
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
							total_withdrawals += float(string)
						elif (row[3] != ''):
							string = row[3].replace(',', '')	
							total_deposits += float(string)

				_write_to_csv(data_to_write, n, output_file)

	print(f"Total withdrawals: {total_withdrawals:.2f}\nTotal deposits: {total_deposits:.2f}")

#--------------------------------------------------------------------------------------------
def _find_explicit_coords(page:pdfplumber.Page):
	'''
		Purpose: responsible for finding the coordinates that will have column and row lines run through them. 
		Parameters: page is a pdfplumber.Page objects which reprsents a single page in the pdf. 
		Return:  a tuple of lists of the x (index 0) and y (index 1) coords that will make the table. 
		Note: I used `draw_rects` method to understand find the x and y coords of the rect objs and apply them to 
				table settings for creation of the table. However, the rect objs do not apply to all the important data, which
				is why `draw_lines` method also came in handy. The combination of the two finding the desired coords possible.
	'''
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
	
	#image.show()

	return x_coords, y_coords	

#--------------------------------------------------------------------------------------------
def _write_to_csv(table_data:list, page_num:int, csv_filename="out.csv"):
	'''
	Purpose: a helper ftn. for the main ftn. that writes the data derived from a pdf page into the specified csv file
	Parameters: csv_filename is the name of the csv file where the derived data is written. Its default is "out.csv"
				table_data is the data to be written 
				page_num is the current page the main ftn. is working on. It lets the program know to only add a header on first page 
	Return: no return 
	'''
	with open(csv_filename, mode= 'a', newline="",  encoding="utf-8") as file: 
		writer = csv.writer(file)
		
		if ((page_num == 0) and (_isThereHeader(csv_filename) == False)): 
			writer.writerow(["Date", "Description", "Withdrawals", "Deposits"])
		
		writer.writerows(table_data)

#--------------------------------------------------------------------------------------------
def _isThereHeader(csv_filename:str):
	'''
	Purpose: a helper ftn. for _write_to_csv ftn. that ensures not to add more than one header in the csv.
	Parameters: csv_filename is the csv file this ftn. checks
	Return: True if there's already a header in the csv file
			False if there's no header in the csv file
	'''
	with open(csv_filename, mode= 'r', encoding="utf-8") as file:
		reader = csv.reader(file)
		if len(list(reader)) == 0: 
			return False 
		else:
			return True 

#--------------------------------------------------------------------------------------------
if __name__ == "__main__":
	main()

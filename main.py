import re

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver import Safari

driver = Safari()
driver.get('http://www.olympedia.org/statistics/medal/country')
year_dd = driver.find_element_by_id('edition_select')
gender_dd = driver.find_element_by_id('athlete_gender')
year_options = year_dd.find_elements_by_tag_name('option')
gender_options = gender_dd.find_elements_by_tag_name('option')
for gender in gender_options[1:]:  # index 0 is omitted because it contains placeholder txt
    gender.click()

    for year in year_options[2:]:  # skipping first two options to start with 1900
        year.click()

the_soup = BeautifulSoup(driver.page_source, 'html.parser')
head = the_soup.find(href=re.compile('USA'))

head.find_all_next('td', limit=5)

try:
   year_val = year.get_attribute('text')
   head = the_soup.find(href=re.compile('USA'))
   medal_values = head.find_all_next('td', limit=5)
   val_lst = [x.string for x in medal_values[1:]] # the first index is the link with the country abbreviation and flag

except:
   val_lst = ['0' for x in range(4)] # we address years team USA did not compete with this option

val_lst.append(gender_val)
val_lst.append(year_val)
usa_lst.append(val_lst)

driver.quit()

output_f = open('output.csv', 'w', newline='')

output_writer = csv.writer(output_f)

for row in usa_lst:
   output_writer.writerow(row)

output_f.close()


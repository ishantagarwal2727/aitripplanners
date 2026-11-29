import csv
from datetime import datetime

# Demonstration estimates in INR, per person, starting from Delhi.
# Name, category, return transport, nightly stay, daily food, daily activities, places
DESTINATIONS = [
    ('Jaipur', 'heritage', 1200, 900, 500, 400, ('City Palace', 'Amber Fort', 'Hawa Mahal')),
    ('Agra', 'heritage', 800, 800, 450, 500, ('Taj Mahal', 'Agra Fort', 'Mehtab Bagh')),
    ('Rishikesh', 'nature', 1400, 900, 500, 300, ('Triveni Ghat', 'Ram Jhula', 'Local market')),
    ('Shimla', 'nature', 2200, 1200, 600, 400, ('Mall Road', 'The Ridge', 'Jakhoo Temple')),
    ('Goa', 'beach', 6500, 1500, 700, 500, ('Miramar Beach', 'Old Goa', 'Panjim')),
    ('Amritsar', 'heritage', 1800, 900, 500, 300, ('Golden Temple', 'Partition Museum', 'Local market')),
    ('Udaipur', 'heritage', 2600, 1100, 550, 500, ('City Palace', 'Lake Pichola', 'Saheliyon Ki Bari')),
    ('Nainital', 'nature', 1800, 1100, 550, 350, ('Naini Lake', 'Mall Road', 'Eco Cave Gardens'))
]
FIELDS = ('date', 'destination', 'days', 'budget', 'cost', 'preference')


def positive_int(prompt, maximum=None):
    while True:
        try:
            value = int(input(prompt))
            if value > 0 and (maximum is None or value <= maximum):
                return value
        except ValueError:
            pass
        print('Enter a valid positive whole number' + (f' (1-{maximum}).' if maximum else '.'))


def estimate(destination, days):
    name, category, travel, hotel, food, activity, places = destination
    return {'transport': travel, 'stay': hotel * (days - 1),
            'food': food * days, 'activities': activity * days}


def recommend(budget, days, preference):
    results = []
    for destination in DESTINATIONS:
        cost = sum(estimate(destination, days).values())
        if cost <= budget:
            match = preference == 'any' or preference == destination[1]
            score = (60 if match else 0) + 40 * (budget - cost) / budget
            results.append({'destination': destination, 'cost': cost, 'score': score})
    return sorted(results, key=lambda item: item['score'], reverse=True)


def itinerary(destination, days):
    places = destination[6]
    plan = []
    for day in range(1, days + 1):
        activity = places[day - 1] if day <= len(places) else 'Flexible sightseeing / rest'
        plan.append(f'Day {day}: {activity}')
    return plan


def save_trip(result, days, budget, preference, filename='trips.csv'):
    with open(filename, 'a+', newline='', encoding='utf-8') as file:
        file.seek(0)
        empty = not file.read(1)
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        if empty:
            writer.writeheader()
        writer.writerow({'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
                         'destination': result['destination'][0], 'days': days,
                         'budget': budget, 'cost': result['cost'], 'preference': preference})


def history():
    try:
        with open('trips.csv', newline='', encoding='utf-8') as file:
            for row in csv.DictReader(file):
                print(f"{row['date']} | {row['destination']} | {row['days']} days | Rs {row['cost']}")
    except FileNotFoundError:
        print('No saved trips yet.')
    except (OSError, KeyError):
        print('Unable to read trip history.')


def plan_trip():
    budget = positive_int('Budget per person (Rs): ')
    days = positive_int('Number of days (1-14): ', 14)
    categories = {destination[1] for destination in DESTINATIONS}
    categories.add('any')
    preference = input('Preference (heritage/nature/beach/any): ').strip().lower()
    while preference not in categories:
        preference = input('Choose heritage, nature, beach or any: ').strip().lower()
    results = recommend(budget, days, preference)
    if not results:
        minimum = min(sum(estimate(d, days).values()) for d in DESTINATIONS)
        print(f'No affordable destination. Minimum estimated budget: Rs {minimum}.')
        return
    print('\nRANKED RECOMMENDATIONS')
    for index, result in enumerate(results, 1):
        print(f"{index}. {result['destination'][0]} | Rs {result['cost']} | Score {result['score']:.1f}/100")
    result = results[positive_int('Select destination number: ', len(results)) - 1]
    destination = result['destination']
    print('\nTRIP PLAN:', destination[0])
    for key, value in estimate(destination, days).items():
        print(f'{key.title()}: Rs {value}')
    print(f"Total: Rs {result['cost']} | Remaining: Rs {budget - result['cost']}")
    for line in itinerary(destination, days):
        print(line)
    if input('Save trip? (y/n): ').strip().lower() == 'y':
        try:
            save_trip(result, days, budget, preference)
            print('Trip saved successfully.')
        except OSError:
            print('Could not save trip.')


def main():
    print('AI TRIP PLANNER | Rule-based travel recommendations')
    print('Demo estimates from Delhi; not live prices or bookings.')
    while True:
        print('\n1. Plan a trip\n2. View saved trips\n3. Exit')
        choice = input('Choice: ').strip()
        if choice == '1':
            plan_trip()
        elif choice == '2':
            history()
        elif choice == '3':
            print('Thank you!')
            break
        else:
            print('Invalid menu choice.')


if __name__ == '__main__':
    main()

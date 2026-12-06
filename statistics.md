[<- Back to README](README.md)

# Statistics 📊
I have 6,996 states (📈100) in Home Assistant.
By domain these are:
- 2 ai_task
- 2 alarm_control_panel
- 380 automation 📉4
- 759 binary_sensor 📈6
- 267 button 📈7
- 35 calendar
- 11 camera 📉1
- 18 climate
- 4 conversation 📉1
- 1 counter
- 26 cover 📈1
- 323 device_tracker 📉6
- 51 event 📉2
- 3 fan
- 15 group 📉1
- 12 image 📈4
- 1 infrared
- 101 input_boolean
- 9 input_datetime
- 126 input_number
- 4 input_select
- 65 input_text
- 70 light 📉2
- 9 lock
- 29 media_player 📈1
- 10 notify
- 373 number 📈27
- 4 person
- 107 predbat 📉1
- 1 radio_frequency
- 3 remote
- 67 scene
- 4 schedule
- 136 script 📈1
- 249 select 📈10
- 2845 sensor 📈55
- 1 siren
- 4 stt
- 1 sun
- 558 switch 📈5
- 2 tag
- 33 text
- 17 time
- 24 timer
- 17 todo 📈4
- 4 tts
- 198 update 📉3
- 1 vacuum
- 3 weather
- 11 zone

## How To ✋
To get the above numbers, use the template from [here](https://www.reddit.com/r/homeassistant/comments/plmy7e/use_this_template_and_show_us_some_details_about/?utm_medium=android_app&utm_source=share)
```
{% set ns = namespace(domains=[]) %}
{%- for s in states -%}
{%- set ns.domains = (ns.domains + [s.domain])|unique|list -%}
{%- endfor %}
I have {{ states|length  }} states in Home Assistant.
By domain these are;
{%- for domain in ns.domains %}
- {{ states[domain]|length }} {{ domain }}
{%- endfor %}
```

from rest_framework.throttling import UserRateThrottle


class ContactMessageThrottle(UserRateThrottle):

    scope = 'contact_message'
    rate = '5/hour'
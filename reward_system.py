def calculate_reward(grade):
    """Returns reward amount in whole GradeCoins based on grade percentage."""
    if grade >= 90:
        return 100
    elif grade >= 80:
        return 50
    elif grade >= 70:
        return 20
    return 5

def get_reward_in_wei(web3_instance, grade):
    """Converts the reward to Wei (18 decimals) for blockchain transactions."""
    reward_amount = calculate_reward(grade)
    return web3_instance.to_wei(reward_amount, 'ether')

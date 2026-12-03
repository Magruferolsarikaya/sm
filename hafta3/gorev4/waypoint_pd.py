"""Gorev 4 (BASLANGIC): turtlesim'de teknenin Gorev 1 PD yasasiyla waypoint takibi.
Abone: /turtle1/pose   Yayin: /turtle1/cmd_vel (10 Hz)
Kazanclar ROS parametresi; calisirken degistirilebilir:
    ros2 param set /waypoint_pd kp 0.1"""
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose

from fishida_egitim.pd_kontrol import kontrol_adimi

VARSAYILAN = {
    # TODO 1: 'kp' ve 'kd' anahtarlarini KTR'deki guncel degerlerle buraya ekleyin.
    #         Bu sozlukteki her anahtar asagida ROS parametresi olarak tanimlaniyor.
    'u_max': 0.8,        # rad/s, KTR
    'v_max': 0.3,        # birim/s (olcek 5 ile ~1,5 m/s'ye denk)
    'olcek': 5.0,        # m / turtlesim birimi
    'varis_m': 2.0,      # KTR: d < 2 m
    'df_m': 15.0,        # KTR: df = min(1, d/15)
    'aci_sarma': True,   # ariza adimi icin kapatilabilir
}


class WaypointPD(Node):

    def __init__(self):
        super().__init__('waypoint_pd')
        for ad, deger in VARSAYILAN.items():
            self.declare_parameter(ad, deger)
        self.declare_parameter('noktalar', [8.0, 5.5, 8.0, 8.0, 3.0, 8.0, 3.0, 3.0])
        n = list(self.get_parameter('noktalar').value)
        self.hedefler = list(zip(n[0::2], n[1::2]))
        self.i = 0
        self.poz = None
        self.bitti = False
        self.sayac = 0
        self.pub = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.sub = self.create_subscription(Pose, '/turtle1/pose', self.poz_geldi, 10)
        self.timer = self.create_timer(0.1, self.dongu)
        self.get_logger().info(f'{len(self.hedefler)} waypoint: {self.hedefler}')

    def poz_geldi(self, msg):
        self.poz = msg

    def dongu(self):
        if self.poz is None or self.bitti:
            return
        if self.i >= len(self.hedefler):
            self.pub.publish(Twist())
            self.bitti = True
            self.get_logger().info('Tum waypointler tamam')
            return
        p = {ad: self.get_parameter(ad).value for ad in VARSAYILAN}
        v, w, vardi, d_m, e = kontrol_adimi(self.poz.x, self.poz.y, self.poz.theta,
                                            self.poz.angular_velocity, self.hedefler[self.i], p)
        if vardi:
            self.get_logger().info(f'WP{self.i + 1} tamam (d = {d_m:.2f} m)')
            self.i += 1
        # TODO 2: bir Twist mesaji olusturun; linear.x = v, angular.z = w yapin ve yayinlayin.
        #         Ipucu: degerleri float(...) ile verin.
        msg=Twist()
        msg.linear.x=float(v)
        msg.angular.z=float(w)
        self.pub.public(msg)
        self.sayac += 1
        if self.sayac % 10 == 0:   # saniyede bir yaz
            self.get_logger().info(f'WP{self.i + 1}  d={d_m:5.1f} m  e={math.degrees(e):+6.1f} der  w={w:+.2f} rad/s')


def main(args=None):
    rclpy.init(args=args)
    node = WaypointPD()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.pub.publish(Twist())
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
